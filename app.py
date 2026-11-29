"""Oyan: Streamlit interface.

Run:  streamlit run app.py

Flow: 1) upload work -> 2) questions, answer + one follow-up each -> 3) gap map.
Everything about the student's work lives only in st.session_state
(memory of this browser session). Nothing is written to disk.
"""
import threading
import time
import tomllib
from pathlib import Path

import streamlit as st

from oyan import loader, privacy, report, session
from oyan.i18n import BLOOM, KINDS, LANG_NAMES, LEVEL_ICON, LEVELS, label, t
from oyan.llm import LLMError, LLMRouter

ROOT = Path(__file__).parent
CONFIG = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))
N_QUESTIONS = CONFIG["app"].get("num_questions", 5)
EXAMPLE = ROOT / "examples" / "aml_lab1_demo.ipynb"  # demo work for the "Try an example" button

st.set_page_config(page_title="Oyan", page_icon="🎓", layout="centered")
ss = st.session_state

# One router per browser session: it keeps the request counter and rate-limit cooldowns.
if "router" not in ss:
    try:
        ss.router = LLMRouter(CONFIG, {"keys": dict(st.secrets["keys"])})
    except (KeyError, FileNotFoundError):
        st.error("API keys not found: create .streamlit/secrets.toml with a [keys] section (see README).")
        st.stop()

# ---------- Sidebar: language + reset (status lines are drawn at the very end) ----------
with st.sidebar:
    langs = CONFIG["app"]["languages"]
    lang = st.selectbox("Language / Язык / Тіл", langs, format_func=lambda c: LANG_NAMES.get(c, c))
    # Accessibility: simple wording of questions and comments (applies to the next AI texts).
    plain = st.toggle(t(lang, "plain"), key="plain", help=t(lang, "plain_help"))
    if st.button(t(lang, "reset")):
        for k in list(ss.keys()):
            if k != "router":
                del ss[k]
        st.rerun()


def lvl(level):
    return f"{LEVEL_ICON[level]} {label(LEVELS, lang, level)}"


def show_parts(refs):
    """Transparency: let the student see exactly which parts a question/grade relies on."""
    if not refs:
        return
    with st.expander(t(lang, "show_parts") + f" ({', '.join(refs)})"):
        st.code(session.excerpt(ss.parts, refs), language=None)


def show_eval(e):
    """One grade: level, reason, exact quote from the answer, parts to reread."""
    st.markdown(f"**{t(lang, 'level_title')}:** {lvl(e['level'])}")
    if e["restates_code"]:
        st.warning(t(lang, "restated"))
    st.markdown(f"**{t(lang, 'why')}:** {e['rationale']}")
    if e["quote"]:
        st.markdown(f"**{t(lang, 'quote')}:** _«{e['quote']}»_")
    st.caption(t(lang, "reread_here", refs=", ".join(e["refs"])) + (f" · {e['model']}" if e.get("model") else ""))


def answer_buttons(text):
    """'Send' and 'I don't know' buttons inside an answer form. Returns (answer, was_sent).

    'I don't know' is one click on purpose: admitting a gap honestly is better than inventing.
    """
    left, right = st.columns(2)
    sent = left.form_submit_button(t(lang, "send"), type="primary")
    dont_know = right.form_submit_button(t(lang, "dont_know"))
    if dont_know:
        return t(lang, "dont_know_text"), True
    return text, sent


def quote(text):
    """Student's answer as a markdown quote; every line gets '>' so long answers stay quoted."""
    st.markdown("\n".join("> " + line for line in (text or "").splitlines()) or "> —")


def start_prefetch(router, parts, text, q_lang, plain):
    """Start making the questions in a background thread right after the work is prepared.

    The student reads the "removed data" table meanwhile, so a slow model (Gemini can take
    1-2 minutes) is less visible. It is the same single request the Start button would make.
    The thread only calls our own code, never st.* functions.
    """
    box = {"lang": q_lang, "plain": plain, "done": False, "questions": None, "error": None}

    def work():
        try:
            box["questions"] = session.generate_questions(router, parts, text, q_lang, N_QUESTIONS, plain)
        except Exception as e:  # shown to the student when they press Start
            box["error"] = e
        box["done"] = True

    threading.Thread(target=work, daemon=True).start()
    return box


def wait_prefetch(box):
    """Wait for the background questions (with the normal spinner) and return them."""
    while not box["done"]:
        time.sleep(0.5)
    if box["error"]:
        raise box["error"]
    return box["questions"]


def run_llm(spinner_text, fn, *args):
    """Call the model with a spinner; show a clear error instead of crashing."""
    try:
        with st.spinner(spinner_text):
            return fn(*args)
    except (LLMError, session.RehearsalError) as e:
        st.error(str(e))
        return None


def prepare_work(filename, data, pasted, extra):
    """Load -> remove personal data -> check length -> start making questions in the background."""
    parts = loader.load_work(filename, data, pasted)
    clean, removed = privacy.redact_parts(parts, extra)
    text = loader.render(clean)
    loader.check_length(text, CONFIG["app"]["max_input_chars"])
    # Keep only the CLEAN version; the original is not stored.
    ss.parts, ss.removed, ss.work_text = clean, removed, text
    # Questions are made from a SQUEEZED version (no glossary, no print/plot/comment lines),
    # so it fits Groq's 8000 tokens/minute. Grading later uses the full cells.
    ss.q_text, ss.squeeze = loader.squeeze(clean)
    ss.gen_failed = False
    ss.prefetch = start_prefetch(ss.router, clean, ss.q_text, lang, plain)


st.title("Oyan")
# Two lines for a first-time visitor (e.g. an expert): what it is, and what happens to the work.
st.write(t(lang, "intro"))
st.info(t(lang, "intro_privacy"), icon="🔒")
if lang == "kk":
    st.caption(t(lang, "kk_note"))

# ======================= Step 1: upload the work =======================
st.header(t(lang, "step1"))
if "questions" not in ss:
    # One click for experts: the demo AML Lab 1 (no outputs, no name/group) and the rehearsal starts.
    if st.button(t(lang, "try_example"), type="primary"):
        try:
            prepare_work(EXAMPLE.name, EXAMPLE.read_bytes(), None, "")
            ss.autostart = True  # Step 2 starts the rehearsal right away
        except (loader.LoadError, OSError) as e:
            st.error(str(e))
    up = st.file_uploader(t(lang, "upload"), type=loader.SUPPORTED)
    pasted = st.text_area(t(lang, "paste"), height=120)
    extra = st.text_input(t(lang, "extra"), help=t(lang, "extra_help"))
    if st.button(t(lang, "prepare")):
        try:
            prepare_work(up.name if up else None, up.getvalue() if up else None, pasted, extra)
        except loader.LoadError as e:
            st.error(str(e))

if "work_text" in ss:
    st.success(t(lang, "loaded", n=len(ss.parts), chars=len(ss.work_text)))
    with st.expander(t(lang, "removed_title") + f" ({len(ss.removed)})", expanded="questions" not in ss):
        if ss.removed:
            st.table([{t(lang, "type"): r["type"], t(lang, "value"): r["value"], t(lang, "where"): r["where"]}
                      for r in ss.removed])
        else:
            st.warning(t(lang, "removed_none"))
    with st.expander(t(lang, "preview")):
        st.code(ss.work_text, language=None)

# ======================= Step 2: questions + dialog =======================
if "work_text" in ss:
    st.header(t(lang, "step2"))
    st.caption(t(lang, "rules"))
    with st.expander(t(lang, "rubric_title")):
        st.markdown(t(lang, "rubric"))

    if "squeeze" not in ss:  # e.g. state prepared by a test
        ss.q_text, ss.squeeze = loader.squeeze(ss.parts)

    if "questions" not in ss:
        sq = ss.squeeze
        st.caption(t(lang, "squeeze_note", short=sq["chars"], full=sq["full_chars"],
                     code_before=sq["code_before"], code_after=sq["code_after"], gloss=sq["glossary_chars"]))
        with st.expander(t(lang, "squeeze_preview")):
            st.code(ss.q_text, language=None)
        if st.button(t(lang, "start"), type="primary") or ss.pop("autostart", False):
            box = ss.get("prefetch")
            ss.prefetch = None  # use the background result once; a retry makes a fresh request
            if box and box["lang"] == lang and box["plain"] == plain:
                qs = run_llm(t(lang, "making_questions"), wait_prefetch, box)
            else:  # no prefetch, or the language was changed after preparing
                qs = run_llm(t(lang, "making_questions"), session.generate_questions,
                             ss.router, ss.parts, ss.q_text, lang, N_QUESTIONS, plain)
            if qs:
                ss.questions, ss.qi, ss.qlang, ss.compact_used = qs, 0, lang, False
                st.rerun()
            else:
                ss.gen_failed = True  # no model took the whole work

        # Fallback, never silent: the student sees what is shortened and decides.
        # Only question generation uses the short version; grading still sees full cells.
        if ss.get("gen_failed"):
            # cut the already squeezed version further (the squeezed one did not get through)
            short, n_cut = loader.compact(ss.squeeze["parts"], CONFIG["app"].get("compact_chars", 15000))
            st.warning(t(lang, "compact_offer", n_cut=n_cut, full=ss.squeeze["chars"], short=len(short)))
            with st.expander(t(lang, "compact_preview")):
                st.code(short, language=None)
            if st.button(t(lang, "compact_btn")):
                qs = run_llm(t(lang, "making_questions"), session.generate_questions,
                             ss.router, ss.parts, short, lang, N_QUESTIONS, plain)
                if qs:
                    ss.questions, ss.qi, ss.qlang, ss.compact_used = qs, 0, lang, True
                    st.rerun()

if "questions" in ss:
    qs = ss.questions
    if ss.get("compact_used"):
        st.caption(t(lang, "compact_used"))
    if qs and qs[0].get("decisions"):
        with st.expander(t(lang, "decisions")):
            st.caption(t(lang, "decisions_help"))
            for d in qs[0]["decisions"]:
                st.markdown(f"- {d}")
    # finished questions, collapsed
    for q in qs[:ss.qi]:
        final = q["eval2"]
        with st.expander(f"{t(lang, 'done_q', i=q['id'])}: {lvl(final['level'])} · {q['focus']}"):
            st.markdown(f"**{q['question']}**")
            quote(q['answer1'])
            st.markdown(f"**{t(lang, 'followup')}:** {q['eval1']['followup']}")
            quote(q['answer2'])
            show_eval(final)

    if ss.qi < len(qs):
        q = qs[ss.qi]
        st.progress(ss.qi / len(qs), text=t(lang, "q_of", i=ss.qi + 1, n=len(qs)))
        st.markdown(f"`{label(KINDS, lang, q['kind'])}` · `Bloom: {label(BLOOM, lang, q['bloom'])}`"
                    + (f" · {t(lang, 'attempt', n=len(ss.attempts) + 1)}" if ss.get("attempts") else ""))
        st.subheader(q["question"])
        st.caption(t(lang, "based_on", refs=", ".join(q["refs"]) or "—"))
        show_parts(q["refs"])

        # round 1: main answer -> grade + one follow-up
        if q["eval1"] is None:
            with st.form(f"a1_{q['id']}"):
                ans = st.text_area(t(lang, "your_answer"), height=150)
                ans, sent = answer_buttons(ans)
                if sent:
                    if not ans.strip():
                        st.warning(t(lang, "empty_answer"))
                    else:
                        e = run_llm(t(lang, "grading"), session.evaluate, ss.router, ss.parts, q, ans, ss.qlang, 1, plain)
                        if e:
                            q["answer1"], q["eval1"] = ans, e
                            st.rerun()
        else:
            quote(q['answer1'])
            show_eval(q["eval1"])
            st.markdown(f"#### {t(lang, 'followup')}")
            st.markdown(f"**{q['eval1']['followup']}**")

            # round 2: answer to the follow-up -> final grade for this question
            if q["eval2"] is None:
                with st.form(f"a2_{q['id']}"):
                    ans2 = st.text_area(t(lang, "your_followup"), height=120)
                    ans2, sent2 = answer_buttons(ans2)
                    if sent2:
                        if not ans2.strip():
                            st.warning(t(lang, "empty_answer"))
                        else:
                            q["answer2"] = ans2  # needed by the round-2 prompt
                            e = run_llm(t(lang, "grading"), session.evaluate, ss.router, ss.parts, q, ans2, ss.qlang, 2, plain)
                            if e:
                                q["eval2"] = e
                                st.rerun()
                            else:
                                q["answer2"] = None
            else:
                quote(q['answer2'])
                show_eval(q["eval2"])
                last = ss.qi == len(qs) - 1
                if st.button(t(lang, "to_map") if last else t(lang, "next"), type="primary"):
                    ss.qi += 1
                    st.rerun()

# ======================= Step 3: gap map =======================
if "questions" in ss and ss.qi >= len(ss.questions):
    st.header(t(lang, "step3"))
    # Build the map once automatically; if it fails, only a button retries it
    # (so ordinary clicks never silently spend requests).
    if "gap_map" not in ss and (not ss.get("map_failed") or st.button(t(lang, "to_map"), type="primary")):
        m = run_llm(t(lang, "making_map"), session.gap_map, ss.router, ss.parts, ss.questions, ss.qlang, plain)
        if m:
            ss.gap_map, ss.map_failed = m, False
        else:
            ss.map_failed = True
    if "gap_map" in ss:
        m = ss.gap_map
        st.warning(t(lang, "not_grade"), icon="ℹ️")
        if m["summary"]:
            st.markdown(f"**{t(lang, 'summary')}:** {m['summary']}")

        # topics in three columns, one per level
        cols = st.columns(3)
        for col, level in zip(cols, session.LEVELS):
            with col:
                st.markdown(f"### {lvl(level)}")
                items = [tp for tp in m["topics"] if tp["level"] == level]
                if not items:
                    st.caption(t(lang, "no_topics"))
                prev = {q["id"]: q.get("prev_level") for q in ss.questions}
                for tp in items:
                    before = prev.get(tp["q"])
                    arrow = f"  \n{LEVEL_ICON[before]} → {LEVEL_ICON[tp['level']]}" if before else ""
                    st.markdown(f"**{tp['topic']}**  \n{', '.join(tp['refs'])}{arrow}")
                    if tp["evidence"]:
                        st.caption(f"«{tp['evidence']}»")

        st.subheader(t(lang, "reread"))
        for r in m["reread"]:
            st.markdown(f"- **{r['ref']}**: {r['why']}")
        show_parts([r["ref"] for r in m["reread"]])

        with st.expander(t(lang, "details")):
            for q in ss.questions:
                st.markdown(f"**Q{q['id']}. {q['question']}**  \n{t(lang, 'based_on', refs=', '.join(q['refs']))}")
                quote(q['answer1'])
                st.markdown(f"_{q['eval1']['rationale']}_")
                st.markdown(f"**{t(lang, 'followup')}:** {q['eval1']['followup']}")
                quote(q['answer2'])
                st.markdown(f"{lvl(q['eval2']['level'])}: _{q['eval2']['rationale']}_")
                st.divider()

        # ---- second attempt: only the weak topics ----
        all_attempts = ss.get("attempts", []) + [{"questions": ss.questions, "map": m}]
        weak = session.weak_questions(ss.questions)
        if weak:
            if st.button(t(lang, "retry_weak") + f" ({len(weak)})", type="primary"):
                new_qs = run_llm(t(lang, "making_retry"), session.generate_retry,
                                 ss.router, ss.parts, ss.questions, ss.qlang, plain)
                if new_qs:
                    ss.attempts = all_attempts  # keep the previous attempt for the report
                    ss.questions, ss.qi = new_qs, 0
                    del ss["gap_map"]
                    st.rerun()
        else:
            st.success(t(lang, "retry_none"))

        # ---- report for the teacher (built locally, downloaded only if the student wants) ----
        st.subheader(t(lang, "teacher_report"))
        st.caption(t(lang, "teacher_help"))
        left, right = st.columns(2)
        left.download_button(t(lang, "download_html"), report.build_html(all_attempts, ss.qlang, ss.router.used),
                             file_name="oyan_report.html", mime="text/html")
        right.download_button(t(lang, "download"), report.build(all_attempts, ss.qlang, ss.router.used),
                              file_name="oyan_report.md", mime="text/markdown")

# ---------- Sidebar status, drawn last so the numbers are up to date ----------
with st.sidebar:
    if ss.router.last_used:
        st.caption(t(lang, "model_line", who=ss.router.last_used))
    st.caption(t(lang, "requests", n=ss.router.successes))
    with st.expander(t(lang, "status_title")):
        for name, paused in ss.router.status():
            st.caption(f"{'⏸' if paused else '✅'} {name}: {t(lang, 'status_blocked' if paused else 'status_ready')}")
        # Explicit warm-up (e.g. before a demo): costs one tiny request per model, says so on the button.
        n_models = len(ss.router.status())
        if st.button(t(lang, "probe", n=n_models)):
            with st.spinner(t(lang, "probing")):
                ss.probe = ss.router.probe()
            st.rerun()
        for name, ok, sec in ss.get("probe", []):
            st.caption(f"{'🟢' if ok else '🔴'} {name}: {sec:.1f} s")
