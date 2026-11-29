"""Rehearsal logic: questions -> answers with one follow-up -> gap map.

Request budget for 5 questions (the goal is about 12 per rehearsal):
  1  generate all questions in one request
  5  grade answer #1 + ask the follow-up (one request per question)
  5  grade the follow-up answer = final level (one request per question)
  1  gap map
  = 12 requests.

Everything the model returns is checked here (allowed values, refs that
really exist, quotes that really are in the student's answer), so the UI
never shows something the model made up about the work.
"""
import re

from . import prompts

LEVELS = ["understands", "unsure", "not_explained"]
KINDS = ["core", "method", "what_if", "limitations"]
BLOOMS = ["understand", "apply", "analyze", "evaluate"]
EXCERPT_CHARS = 5000  # max size of the referenced parts sent with each grading request


class RehearsalError(Exception):
    """The model's answer could not be used (e.g. no valid questions)."""


def _system(lang):
    return prompts.SYSTEM.format(lang_name=prompts.LANG_NAMES_FOR_MODEL[lang])


def _clean_refs(refs, known):
    """Keep only refs that exist in the work ("Cell 12"), in order, no duplicates."""
    out = []
    for r in refs or []:
        r = str(r).strip().strip("[]")
        r = r.split("|")[0].strip()  # "Cell 12 | code" -> "Cell 12"
        m = re.match(r"(?i)(cell|part)\s*(\d+)", r)
        if m:
            r = f"{m.group(1).capitalize()} {m.group(2)}"
        if r in known and r not in out:
            out.append(r)
    return out


def _ref_key(ref):
    """Sort "Cell 2" before "Cell 10"."""
    kind, _, num = ref.partition(" ")
    return (kind, int(num) if num.isdigit() else 0)


def excerpt(parts, refs, limit=EXCERPT_CHARS):
    """Text of the referenced parts only (not the whole work) to keep requests small."""
    chosen = [p for p in parts if p["ref"] in refs] or parts[:2]
    text = "\n\n".join(f"[{p['ref']} | {p['kind']}]\n{p['text']}" for p in chosen)
    return text[:limit] + ("\n[...cut...]" if len(text) > limit else "")


def outline(parts):
    """'Cell 3: ### 3.1 Dataset Dimensions' for each part: a cheap table of contents."""
    lines = []
    for p in parts:
        first = next((l.strip() for l in p["text"].splitlines() if l.strip()), "")
        lines.append(f"{p['ref']}: {first[:90]}")
    return "\n".join(lines)


# ---------- 1 request: all questions ----------

def generate_questions(router, parts, work_text, lang, n=5):
    known = {p["ref"] for p in parts}
    user = prompts.QUESTIONS.format(work=work_text, n=n, n_mid_end=n - 1,
                                    lang_name=prompts.LANG_NAMES_FOR_MODEL[lang])
    data = router.ask_json(_system(lang), user, purpose="questions")
    questions = []
    for q in data.get("questions", []):
        text = str(q.get("question", "")).strip()
        if not text:
            continue
        questions.append({
            "id": len(questions) + 1,
            "kind": q.get("kind") if q.get("kind") in KINDS else "method",
            "bloom": q.get("bloom") if q.get("bloom") in BLOOMS else "analyze",
            "question": text,
            "refs": _clean_refs(q.get("refs"), known),
            "focus": str(q.get("focus", "")).strip() or text[:40],
            "look_for": [str(x) for x in q.get("look_for", [])][:3],
            # filled during the dialog:
            "answer1": None, "eval1": None, "answer2": None, "eval2": None,
        })
    if len(questions) < 3:
        raise RehearsalError("The model did not return enough questions. Please try again.")
    return questions[:n]


# ---------- 1 request per answer: grade + follow-up ----------

def quote_in_answer(quote, answer):
    """True if the model's quote really appears in the student's answer."""
    norm = lambda s: re.sub(r"\s+", " ", s or "").strip().lower().strip(".,;:!?\"'«»")
    q = norm(quote)
    return bool(q) and q in norm(answer)


def evaluate(router, parts, q, answer, lang, round_no):
    known = {p["ref"] for p in parts}
    lang_name = prompts.LANG_NAMES_FOR_MODEL[lang]
    if round_no == 1:
        history, rules = "", prompts.ROUND1_RULES.format(lang_name=lang_name)
    else:
        history = prompts.HISTORY_ROUND2.format(first_answer=q["answer1"], followup=q["eval1"]["followup"])
        rules = prompts.ROUND2_RULES
    user = prompts.EVALUATE.format(
        kind=q["kind"], bloom=q["bloom"], question=q["question"],
        excerpt=excerpt(parts, q["refs"]), look_for="; ".join(q["look_for"]) or "-",
        history=history, round_no=round_no, answer=answer.strip() or "(empty)",
        lang_name=lang_name, round_rules=rules,
    )
    data = router.ask_json(_system(lang), user, purpose=f"grade q{q['id']} r{round_no}")

    level = data.get("level") if data.get("level") in LEVELS else "unsure"
    restates = bool(data.get("restates_code"))
    if restates and level == "understands":
        level = "unsure"  # rule: paraphrasing code is never "understands"
    quote = str(data.get("quote", "")).strip()
    result = {
        "level": level,
        "restates_code": restates,
        # show a quote only if it is really in the answer (transparency, no made-up quotes)
        "quote": quote if quote_in_answer(quote, answer) else "",
        "rationale": str(data.get("rationale", "")).strip(),
        "refs": _clean_refs(data.get("refs"), known) or q["refs"],
        "followup": str(data.get("followup", "")).strip() if round_no == 1 else "",
    }
    if round_no == 1 and not result["followup"]:
        # we promised exactly one follow-up; a safe generic one if the model forgot
        result["followup"] = {"ru": "Почему ты выбрал(а) именно такое решение в этой части работы?",
                              "en": "Why did you choose exactly this solution in this part of the work?",
                              "kk": "Неліктен жұмыстың осы бөлігінде дәл осы шешімді таңдадыңыз?"}[lang]
    return result


# ---------- 1 request: gap map ----------

def gap_map(router, parts, questions, lang):
    known = {p["ref"] for p in parts}
    blocks = []
    for q in questions:
        final = (q["eval2"] or q["eval1"] or {}).get("level", "not_explained")
        blocks.append(
            f"Q{q['id']} focus: {q['focus']}\nQuestion: {q['question']}\nRefs: {', '.join(q['refs'])}\n"
            f"Answer 1: {q['answer1']}\nFollow-up: {(q['eval1'] or {}).get('followup', '')}\n"
            f"Answer 2: {q['answer2']}\nFINAL LEVEL: {final}\n"
            f"Grader notes: {(q['eval1'] or {}).get('rationale', '')} | {(q['eval2'] or {}).get('rationale', '')}"
        )
    user = prompts.GAP_MAP.format(
        outline=outline(parts), results="\n\n".join(blocks),
        lang_name=prompts.LANG_NAMES_FOR_MODEL[lang],
    )
    data = router.ask_json(_system(lang), user, purpose="gap map")

    # Topic levels come from the graded answers (deterministic), the model only names
    # the topic and picks the evidence quote. So the map can't contradict the grading.
    names = {}
    for tp in data.get("topics", []):
        try:
            names[int(tp.get("q"))] = tp
        except (TypeError, ValueError):
            continue
    topics = []
    for q in questions:
        final = q["eval2"] or q["eval1"]
        tp = names.get(q["id"], {})
        ev = str(tp.get("evidence", "")).strip()
        answers = f"{q['answer1'] or ''} {q['answer2'] or ''}"
        topics.append({
            "q": q["id"],
            "topic": str(tp.get("topic", "")).strip() or q["focus"],
            "level": final["level"],
            # quote from the final grading, so it always supports the final level
            "evidence": final["quote"] or (ev if quote_in_answer(ev, answers) else ""),
            "refs": sorted(set(q["refs"]) | set(final["refs"]), key=_ref_key),
        })
    # "Reread" only for weak topics: refs must belong to a question that was not "understands".
    weak = [q for q in questions if (q["eval2"] or q["eval1"])["level"] != "understands"]
    weak_refs = {r for q in weak for r in q["refs"] + (q["eval2"] or q["eval1"])["refs"]}
    reread = []
    for r in data.get("reread", []):
        ref = _clean_refs([r.get("ref")], known)
        if ref and ref[0] in weak_refs and ref[0] not in [x["ref"] for x in reread]:
            reread.append({"ref": ref[0], "why": str(r.get("why", "")).strip()})
    # every weak question gets at least one ref to reread, even if the model skipped it
    for q in sorted(weak, key=lambda q: (q["eval2"] or q["eval1"])["level"] != "not_explained"):
        if q["refs"] and not set(q["refs"]) & {x["ref"] for x in reread}:
            reread.append({"ref": q["refs"][-1], "why": q["question"]})
    reread = reread[:5]
    return {"topics": topics, "reread": reread, "summary": str(data.get("summary", "")).strip()}


# ---------- 1 request: new questions only on weak topics (second attempt) ----------

def weak_questions(questions):
    """Questions whose final level is not "understands"."""
    return [q for q in questions if (q["eval2"] or q["eval1"])["level"] != "understands"]


def generate_retry(router, parts, questions, lang):
    """One new question per weak topic. Each new question remembers the old level,
    so the next gap map can show progress (before -> after)."""
    known = {p["ref"] for p in parts}
    weak = weak_questions(questions)
    if not weak:
        return []
    refs = sorted({r for q in weak for r in q["refs"]}, key=_ref_key)
    lines = []
    for i, q in enumerate(weak, 1):
        final = q["eval2"] or q["eval1"]
        lines.append(f"Topic {i}: {q['focus']}\n  old question: {q['question']}\n"
                     f"  final level: {final['level']}\n  grader note: {final['rationale']}")
    user = prompts.RETRY.format(excerpt=excerpt(parts, refs, limit=EXCERPT_CHARS * 2), weak="\n".join(lines),
                                lang_name=prompts.LANG_NAMES_FOR_MODEL[lang])
    data = router.ask_json(_system(lang), user, purpose="retry questions")
    by_topic = {}
    for nq in data.get("questions", []):
        try:
            tid = int(nq.get("topic_id"))
        except (TypeError, ValueError):
            continue
        if 1 <= tid <= len(weak) and tid not in by_topic and str(nq.get("question", "")).strip():
            by_topic[tid] = nq
    out = []
    for tid, old in enumerate(weak, 1):
        nq = by_topic.get(tid)
        if not nq:
            continue
        out.append({
            "id": len(out) + 1,
            "kind": old["kind"], "bloom": old["bloom"],
            "question": str(nq["question"]).strip(),
            "refs": _clean_refs(nq.get("refs"), known) or old["refs"],
            "focus": old["focus"],  # keep the same topic name so progress is easy to see
            "look_for": [str(x) for x in nq.get("look_for", [])][:3] or old["look_for"],
            "prev_level": (old["eval2"] or old["eval1"])["level"],
            "answer1": None, "eval1": None, "answer2": None, "eval2": None,
        })
    if not out:
        raise RehearsalError("The model did not return new questions. Please try again.")
    return out
