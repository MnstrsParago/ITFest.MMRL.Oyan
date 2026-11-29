"""Report for the teacher, built locally from the session (no AI request).

It contains the student's own answers as quotes, the AI's reasons and the
gap map. It never says "copied" / "cheated": the AI cannot judge authorship,
so the report says the decision belongs to the teacher.
The file is created in memory and downloaded only if the student wants.
"""
import html
from datetime import date

from .i18n import BLOOM, KINDS, LEVELS, label

TXT = {
    "en": {
        "title": "Oyan: defense rehearsal report",
        "date": "Date", "models": "AI models used", "attempt": "Attempt",
        "disclaimer": "This is a self-rehearsal made by the student before submission. It is NOT a grade and NOT a check for "
                      "plagiarism or AI use: the AI cannot tell who wrote the work. Levels are the AI's opinion with reasons and "
                      "quotes, and may be wrong. **The decision is always the teacher's.**",
        "privacy": "Personal data (name, group, e-mail, ID) was removed from the work before it was sent to the AI.",
        "map": "Gap map", "reread": "Parts the student was advised to reread",
        "questions": "Questions and answers", "based_on": "Based on", "answer": "Student's answer",
        "followup": "Follow-up", "answer2": "Answer to the follow-up", "level": "Final level", "reason": "Reason",
        "before": "before",
    },
    "ru": {
        "title": "Oyan: отчёт о репетиции защиты",
        "date": "Дата", "models": "Использованные модели ИИ", "attempt": "Попытка",
        "disclaimer": "Это самостоятельная репетиция студента до сдачи. Это НЕ оценка и НЕ проверка на плагиат или "
                      "использование ИИ: ИИ не может определить, кто написал работу. Уровни это мнение ИИ с обоснованием и "
                      "цитатами, и оно может ошибаться. **Решение всегда за преподавателем.**",
        "privacy": "Личные данные (имя, группа, e-mail, ID) были вырезаны из работы до отправки в ИИ.",
        "map": "Карта пробелов", "reread": "Что студенту посоветовано перечитать",
        "questions": "Вопросы и ответы", "based_on": "Опирается на", "answer": "Ответ студента",
        "followup": "Уточняющий вопрос", "answer2": "Ответ на уточнение", "level": "Итоговый уровень", "reason": "Обоснование",
        "before": "было",
    },
    "kk": {
        "title": "Oyan: қорғауды жаттықтыру есебі",
        "date": "Күні", "models": "Қолданылған ЖИ модельдері", "attempt": "Әрекет",
        "disclaimer": "Бұл студенттің тапсыру алдындағы өзіндік жаттығуы. Бұл баға ЕМЕС және плагиатты немесе ЖИ қолдануды "
                      "тексеру ЕМЕС: ЖИ жұмысты кім жазғанын анықтай алмайды. Деңгейлер негіздемесі мен дәйексөздері бар ЖИ пікірі, "
                      "ол қателесуі мүмкін. **Шешім әрқашан оқытушыда.**",
        "privacy": "Жеке деректер (аты-жөні, тобы, e-mail, ID) ЖИ-ге жібермес бұрын жұмыстан өшірілді.",
        "map": "Олқылықтар картасы", "reread": "Студентке қайта оқуға кеңес берілген бөліктер",
        "questions": "Сұрақтар мен жауаптар", "based_on": "Негізі", "answer": "Студенттің жауабы",
        "followup": "Нақтылау сұрағы", "answer2": "Нақтылауға жауап", "level": "Қорытынды деңгей", "reason": "Негіздеме",
        "before": "бұрын",
    },
}


def _quote(text):
    """Markdown blockquote that keeps the student's line breaks."""
    return "\n".join("> " + line for line in (text or "").splitlines()) or "> —"


def build(attempts, lang, models_used):
    """attempts: list of {"questions": [...], "map": {...}} (1st try, then retries)."""
    x = TXT.get(lang, TXT["en"])
    out = [f"# {x['title']}", "",
           f"**{x['date']}:** {date.today().isoformat()}  ",
           f"**{x['models']}:** {', '.join(sorted(models_used)) or '—'}", "",
           f"> {x['disclaimer']}", "", f"_{x['privacy']}_", ""]
    for n, att in enumerate(attempts, 1):
        out += [f"## {x['attempt']} {n}", "", f"### {x['map']}", ""]
        m = att.get("map") or {}
        for lv in ("understands", "unsure", "not_explained"):
            topics = [tp for tp in m.get("topics", []) if tp["level"] == lv]
            names = "; ".join(f"{tp['topic']} ({', '.join(tp['refs'])})" for tp in topics) or "—"
            out.append(f"- **{label(LEVELS, lang, lv)}:** {names}")
        if m.get("reread"):
            out += ["", f"**{x['reread']}:**"] + [f"- {r['ref']}: {r['why']}" for r in m["reread"]]
        out += ["", f"### {x['questions']}", ""]
        for q in att["questions"]:
            final = q["eval2"] or q["eval1"]
            if not final:
                continue
            prev = f" ({x['before']}: {label(LEVELS, lang, q['prev_level'])})" if q.get("prev_level") else ""
            out += [
                f"**Q{q['id']}. {q['question']}**  ",
                f"_{label(KINDS, lang, q['kind'])} · Bloom: {label(BLOOM, lang, q['bloom'])} · "
                f"{x['based_on']}: {', '.join(q['refs']) or '—'}_", "",
                f"{x['answer']}:", _quote(q["answer1"]), "",
                f"{x['followup']}: {q['eval1']['followup']}", "",
                f"{x['answer2']}:", _quote(q["answer2"]), "",
                f"**{x['level']}:** {label(LEVELS, lang, final['level'])}{prev}  ",
                f"**{x['reason']}:** {final['rationale']}" + (f" _({final['model']})_" if final.get("model") else ""), "", "---", "",
            ]
    return "\n".join(out)


def build_html(attempts, lang, models_used):
    """The same report as a simple web page: opens in any browser, easy to print to PDF.
    Every text is escaped, so a student's answer like "<script>" is shown as text, never run."""
    x = TXT.get(lang, TXT["en"])
    e = html.escape
    icon = {"understands": "🟢", "unsure": "🟡", "not_explained": "🔴"}
    body = [f"<h1>{e(x['title'])}</h1>",
            f"<p><b>{e(x['date'])}:</b> {date.today().isoformat()}<br><b>{e(x['models'])}:</b> "
            f"{e(', '.join(sorted(models_used)) or '—')}</p>",
            f"<p class='note'>{e(x['disclaimer'].replace('**', ''))}</p>", f"<p><i>{e(x['privacy'])}</i></p>"]
    for n, att in enumerate(attempts, 1):
        m = att.get("map") or {}
        body += [f"<h2>{e(x['attempt'])} {n}</h2>", f"<h3>{e(x['map'])}</h3>", "<ul>"]
        for lv in ("understands", "unsure", "not_explained"):
            topics = [tp for tp in m.get("topics", []) if tp["level"] == lv]
            names = "; ".join(f"{tp['topic']} ({', '.join(tp['refs'])})" for tp in topics) or "—"
            body.append(f"<li>{icon[lv]} <b>{e(label(LEVELS, lang, lv))}:</b> {e(names)}</li>")
        body.append("</ul>")
        if m.get("reread"):
            body += [f"<p><b>{e(x['reread'])}:</b></p><ul>"] + \
                    [f"<li>{e(r['ref'])}: {e(r['why'])}</li>" for r in m["reread"]] + ["</ul>"]
        body.append(f"<h3>{e(x['questions'])}</h3>")
        for q in att["questions"]:
            final = q["eval2"] or q["eval1"]
            if not final:
                continue
            prev = f" ({x['before']}: {label(LEVELS, lang, q['prev_level'])})" if q.get("prev_level") else ""
            body += [
                "<div class='q'>",
                f"<p><b>Q{q['id']}. {e(q['question'])}</b><br><small>{e(label(KINDS, lang, q['kind']))} · Bloom: "
                f"{e(label(BLOOM, lang, q['bloom']))} · {e(x['based_on'])}: {e(', '.join(q['refs']) or '—')}</small></p>",
                f"<p>{e(x['answer'])}:</p><blockquote>{e(q['answer1'] or '—')}</blockquote>",
                f"<p>{e(x['followup'])}: {e(q['eval1']['followup'])}</p>",
                f"<p>{e(x['answer2'])}:</p><blockquote>{e(q['answer2'] or '—')}</blockquote>",
                f"<p>{icon[final['level']]} <b>{e(x['level'])}:</b> {e(label(LEVELS, lang, final['level']) + prev)}<br>"
                f"<b>{e(x['reason'])}:</b> {e(final['rationale'])}"
                + (f" <small>({e(final['model'])})</small>" if final.get("model") else "") + "</p>",
                "</div>",
            ]
    style = ("body{font-family:system-ui,sans-serif;max-width:820px;margin:24px auto;padding:0 16px;line-height:1.5;color:#111}"
             ".note{border-left:4px solid #888;padding:8px 12px;background:#f4f4f4}"
             "blockquote{white-space:pre-wrap;border-left:3px solid #bbb;margin:0 0 8px;padding:4px 12px;color:#333}"
             ".q{border-top:1px solid #ddd;padding-top:8px}")
    return (f"<!doctype html><html lang='{e(lang)}'><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width, initial-scale=1'><title>{e(x['title'])}</title>"
            f"<style>{style}</style></head><body>{''.join(body)}</body></html>")
