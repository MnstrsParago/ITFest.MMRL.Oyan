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


def _dicts(data, key):
    """data[key] as a list of dicts; anything else from the model is ignored instead of crashing."""
    value = data.get(key) if isinstance(data, dict) else None
    return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []


def _strings(value, limit=3):
    """A list of short strings (a single string becomes a one-item list, not a list of letters)."""
    if isinstance(value, str):
        value = [value]
    return [str(x) for x in value][:limit] if isinstance(value, list) else []


# "(e.g. R², RMSE)" inside a question tells the student what to say, so such brackets are removed.
EXAMPLES_RE = re.compile(r"\s*\((?:например|напр\.|e\.g\.|for example|for instance|мысалы)[^)]*\)", re.I)


def strip_examples(text):
    return EXAMPLES_RE.sub("", text).strip()


# The decisions list is shown to the student, so it must say WHAT and WHERE, never WHY:
# "log(SalePrice) because of skewness — Cell 20" -> "log(SalePrice) — Cell 20".
REASON_RE = re.compile(
    r",?\s+(?:из-за|потому что|так как|поскольку|чтобы|для того|ради|because|due to|since|so that|in order to|"
    r"себебі|себепті|үшін)\b.*?(?=\s+[—–-]\s+(?:Cell|Part)\b|$)", re.I)


def strip_reason(text):
    return REASON_RE.sub("", text).strip()


def _system(lang, plain=False):
    """Shared rules for every request; plain=True adds the simple-wording mode (accessibility)."""
    return (prompts.SYSTEM.format(lang_name=prompts.LANG_NAMES_FOR_MODEL[lang])
            + prompts.LANG_EXAMPLES.get(lang, "")  # e.g. native-speaker Kazakh examples
            + (prompts.PLAIN if plain else ""))


def _clean_refs(refs, known):
    """Keep only refs that exist in the work ("Cell 12"), in order, no duplicates."""
    if isinstance(refs, str):
        refs = [refs]  # a single "Cell 12" string, not a list
    out = []
    for r in refs if isinstance(refs, list) else []:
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

def generate_questions(router, parts, work_text, lang, n=5, plain=False):
    known = {p["ref"] for p in parts}
    user = prompts.QUESTIONS.format(work=work_text, n=n, n_mid_end=n - 1,
                                    lang_name=prompts.LANG_NAMES_FOR_MODEL[lang])
    data = router.ask_json(_system(lang, plain), user, purpose="questions")
    questions = []
    for q in _dicts(data, "questions"):
        text = strip_examples(str(q.get("question", "")))
        if not text:
            continue
        questions.append({
            "id": len(questions) + 1,
            "kind": q.get("kind") if q.get("kind") in KINDS else "method",
            "bloom": q.get("bloom") if q.get("bloom") in BLOOMS else "analyze",
            "question": text,
            "refs": _clean_refs(q.get("refs"), known),
            "focus": str(q.get("focus", "")).strip() or text[:40],
            "look_for": _strings(q.get("look_for")),
            # filled during the dialog:
            "answer1": None, "eval1": None, "answer2": None, "eval2": None,
        })
    if len(questions) < 3:
        raise RehearsalError("The model did not return enough questions. Please try again.")
    # Keep Bloom order even if the model mixed it up: core -> method / what-if -> limitations.
    order = {"core": 0, "method": 1, "what_if": 1, "limitations": 2}
    questions = sorted(questions, key=lambda q: order[q["kind"]])[:n]
    for i, q in enumerate(questions, 1):
        q["id"] = i
    # The decisions the model found in the work (what was done + where). Shown to the student
    # for transparency: what the questions are built from. Same list is kept in every question.
    decisions = [strip_reason(strip_examples(d)) for d in _strings(data.get("decisions"), limit=10)]
    for q in questions:
        q["decisions"] = decisions
    return questions[:n]


# ---------- 1 request per answer: grade + follow-up ----------

def quote_in_answer(quote, answer):
    """True if the model's quote really appears in the student's answer."""
    norm = lambda s: re.sub(r"\s+", " ", s or "").strip().lower().strip(".,;:!?\"'«»")
    q = norm(quote)
    return bool(q) and q in norm(answer)


# ---------- hint guard: the student must not get the answer through our words ----------
# The hidden rubric ("look_for") names what a good answer contains. If a word from it shows up in
# the rationale or the follow-up, but the student and the question never used it, that word is a hint.
STEM = 5  # compare the first 5 letters: rough, but works for Russian / Kazakh word endings
WORD_RE = re.compile(r"[^\W\d_]{5,}")
# rubric "meta" words that are not hints (mentions, explains, model, answer...)
NOT_HINTS = {
    "объяс", "упоми", "ссыла", "связы", "указы", "модел", "ответ", "работ", "влиян", "влияе", "опред",
    "показ", "произ", "данны", "котор", "почем", "также", "может", "этого", "через", "решен",
    "повли", "измен", "приве", "получ", "значе", "важно", "испол", "оценк", "трени", "обуча",
    "резул", "качес", "предс", "прогн", "testi", "train", "value", "chang", "resul", "valid", "impac",
    "menti", "expla", "links", "model", "answe", "relat", "affec", "effec", "which", "about", "would",
    "түсін", "айтад", "байла", "модел", "жауап", "жұмыс", "әсері", "арқыл",
    "сипат", "дерек", "нәтиж", "көрсе", "қолда", "өзгер", "описы", "конкр", "приме", "могут",
}


def _stems(text):
    return {w.lower()[:STEM] for w in WORD_RE.findall(str(text or ""))}


def hint_stems(q, answers):
    """Stems from the hidden rubric that the question and the student's answers do NOT contain."""
    seen = q["question"] + " " + " ".join(a or "" for a in answers)
    allowed = _stems(seen) | _stems(to_cyrillic(seen))  # "alpha" in the question allows "альфа"
    return _stems(" ".join(q["look_for"])) - allowed - NOT_HINTS


LATIN_TO_CYRILLIC = {"alpha": "альфа", "lambda": "лямбда", "beta": "бета", "sigma": "сигма",
                     "pipeline": "пайплайн", "lasso": "лассо", "ridge": "ридж"}


def to_cyrillic(text):
    """The same ML words written in Cyrillic, so a transliteration is not taken for a hint."""
    low = text.lower()
    return " ".join(cyr for lat, cyr in LATIN_TO_CYRILLIC.items() if lat in low)


def leaked(texts, stems):
    found = set()
    for t in texts:
        found |= _stems(t) & stems
    return sorted(found)


SAFE_RATIONALE = {
    "understands": {"ru": "Ответ объясняет причину своими словами.", "en": "The answer explains the reason in your own words.",
                    "kk": "Жауап себебін өз сөзіңмен түсіндіреді."},
    "unsure": {"ru": "Ответ раскрывает вопрос только частично.", "en": "The answer covers the question only partly.",
               "kk": "Жауап сұрақты ішінара ғана ашады."},
    "not_explained": {"ru": "Ответ пока не объясняет, почему.", "en": "The answer does not yet explain why.",
                      "kk": "Жауап әзірге неліктен екенін түсіндірмейді."},
}
# Neutral follow-ups by question kind (used only if the model's own follow-up had hints or was empty).
SAFE_FOLLOWUP = {
    "core": {"ru": "Что именно в твоих результатах ({refs}) подтверждает этот ответ?",
             "en": "What exactly in your results ({refs}) supports this answer?",
             "kk": "Нәтижелеріңдегі ({refs}) нақты не бұл жауапты дәлелдейді?"},
    "method": {"ru": "Почему ты выбрал(а) именно это решение, а не другое? Посмотри ещё раз на {refs}.",
               "en": "Why did you choose this solution and not another one? Look again at {refs}.",
               "kk": "Неліктен басқасын емес, дәл осы шешімді таңдадың? {refs} бөлігін қайта қара."},
    "what_if": {"ru": "Что конкретно изменилось бы в твоих результатах? Посмотри ещё раз на {refs}.",
                "en": "What exactly would change in your results? Look again at {refs}.",
                "kk": "Нәтижелеріңде нақты не өзгерер еді? {refs} бөлігін қайта қара."},
    "limitations": {"ru": "Как это ограничение может изменить выводы твоей работы ({refs})?",
                    "en": "How could this limitation change the conclusions of your work ({refs})?",
                    "kk": "Бұл шектеу жұмысыңның қорытындыларын ({refs}) қалай өзгертуі мүмкін?"},
}


# A word that mixes Cyrillic and Latin letters ("сипаттamadı") is model garbage, never real text:
# code names like LotFrontage are fully Latin, Russian/Kazakh words fully Cyrillic.
MIXED_RE = re.compile(r"(?=\w*[а-яёәғқңөұүһі])(?=\w*[a-z])\w+", re.I)


def garbled(text):
    return bool(MIXED_RE.search(text or ""))


def safe_followup(q, lang):
    return SAFE_FOLLOWUP.get(q["kind"], SAFE_FOLLOWUP["method"])[lang].format(refs=", ".join(q["refs"]) or "—")


def evaluate(router, parts, q, answer, lang, round_no, plain=False):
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
    purpose = f"grade q{q['id']} r{round_no}"
    data = router.ask_json(_system(lang, plain), user, purpose=purpose)

    # Hint guard: one rewrite if the reply uses rubric words the student never used.
    # Only for weak answers: if the student already understands, naming a term gives nothing away.
    answers = [q.get("answer1"), answer] if round_no == 2 else [answer]
    stems = hint_stems(q, answers)
    weak_answer = data.get("level") != "understands"
    bad = leaked([data.get("rationale", ""), data.get("followup", "")], stems) if weak_answer else []
    hint_fixed = False
    if bad:
        print(f"[Oyan guard] {purpose}: hint words {bad} -> asking for a rewrite", flush=True)
        words = sorted({w for w in WORD_RE.findall(" ".join(q["look_for"])) if w.lower()[:STEM] in bad})
        first = data
        level_now = first.get("level") if first.get("level") in LEVELS else "unsure"
        rewrite = router.ask_json(_system(lang, plain), user + prompts.REWRITE_NO_HINTS.format(
            words=", ".join(words), level=level_now), purpose=purpose + " rewrite")
        # The rewrite only changes the WORDING. The grade itself (level, code-retelling flag,
        # quote) stays from the first reply, so asking again can't change the student's level.
        data = {**rewrite, "level": first.get("level"), "restates_code": first.get("restates_code"),
                "quote": first.get("quote")}
        bad = leaked([data.get("rationale", ""), data.get("followup", "")], stems)
        hint_fixed = bool(bad)  # still leaking -> neutral texts below
        if bad:
            print(f"[Oyan guard] {purpose}: still {bad} -> neutral rationale/follow-up", flush=True)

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
        "model": router.last_used,  # which provider/model gave this grade (shown to the student)
    }
    if hint_fixed or garbled(result["rationale"]):
        result["rationale"] = SAFE_RATIONALE[level][lang]
    if round_no == 1 and (hint_fixed or garbled(result["followup"])):
        result["followup"] = safe_followup(q, lang)
    if round_no == 1 and not result["followup"]:
        # we promised exactly one follow-up; a safe generic one if the model forgot
        result["followup"] = safe_followup(q, lang)
    return result


# ---------- 1 request: gap map ----------

def gap_map(router, parts, questions, lang, plain=False):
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
    data = router.ask_json(_system(lang, plain), user, purpose="gap map")

    # Topic levels come from the graded answers (deterministic), the model only names
    # the topic and picks the evidence quote. So the map can't contradict the grading.
    names = {}
    for tp in _dicts(data, "topics"):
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
    for r in _dicts(data, "reread"):
        ref = _clean_refs([r.get("ref")], known)
        if ref and ref[0] in weak_refs and ref[0] not in [x["ref"] for x in reread]:
            reread.append({"ref": ref[0], "why": str(r.get("why", "")).strip()})
    # every weak question gets at least one ref to reread, even if the model skipped it
    for q in sorted(weak, key=lambda q: (q["eval2"] or q["eval1"])["level"] != "not_explained"):
        if q["refs"] and not set(q["refs"]) & {x["ref"] for x in reread}:
            reread.append({"ref": q["refs"][-1], "why": q["question"]})
    reread = reread[:5]

    # Hint guard for the map (no extra request): a reread note that leaks rubric words of a weak
    # question is replaced by that question itself; a leaking summary by a plain local one.
    weak_stems = {}
    for q in weak:
        stems = hint_stems(q, [q["answer1"], q["answer2"]])
        for ref in q["refs"] + (q["eval2"] or q["eval1"])["refs"]:
            weak_stems.setdefault(ref, (set(), q))[0].update(stems)
    for r in reread:
        stems, q = weak_stems.get(r["ref"], (set(), None))
        if q and (leaked([r["why"]], stems) or garbled(r["why"])):
            print(f"[Oyan guard] gap map: hint in reread note for {r['ref']} -> using the question", flush=True)
            r["why"] = q["question"]
    summary = str(data.get("summary", "")).strip()
    all_weak_stems = set().union(*[s for s, _ in weak_stems.values()]) if weak_stems else set()
    if not summary or leaked([summary], all_weak_stems) or garbled(summary):
        print("[Oyan guard] gap map: hint in summary -> local summary", flush=True)
        summary = local_summary(topics, lang)
    return {"topics": topics, "reread": reread, "summary": summary}


def local_summary(topics, lang):
    """Plain summary from topic names only, used when the model's summary had hints."""
    good = ", ".join(tp["topic"] for tp in topics if tp["level"] == "understands") or "—"
    weak = ", ".join(tp["topic"] for tp in topics if tp["level"] != "understands") or "—"
    return {
        "ru": f"Уверенно объясняешь: {good}. Стоит перечитать и проговорить ещё раз: {weak}.",
        "en": f"You explain confidently: {good}. Worth rereading and saying again: {weak}.",
        "kk": f"Сенімді түсіндіресің: {good}. Қайта оқып, тағы айтып көру керек: {weak}.",
    }[lang]


# ---------- 1 request: new questions only on weak topics (second attempt) ----------

def weak_questions(questions):
    """Questions whose final level is not "understands"."""
    return [q for q in questions if (q["eval2"] or q["eval1"])["level"] != "understands"]


def generate_retry(router, parts, questions, lang, plain=False):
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
    data = router.ask_json(_system(lang, plain), user, purpose="retry questions")
    by_topic = {}
    for nq in _dicts(data, "questions"):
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
            "question": strip_examples(str(nq["question"])),
            "refs": _clean_refs(nq.get("refs"), known) or old["refs"],
            "focus": old["focus"],  # keep the same topic name so progress is easy to see
            "look_for": _strings(nq.get("look_for")) or old["look_for"],
            "prev_level": (old["eval2"] or old["eval1"])["level"],
            "answer1": None, "eval1": None, "answer2": None, "eval2": None,
        })
    if not out:
        raise RehearsalError("The model did not return new questions. Please try again.")
    return out
