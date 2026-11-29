"""Interface strings. Missing keys in a language fall back to English."""

LANG_NAMES = {"ru": "Русский", "en": "English", "kk": "Қазақша"}

T = {
    "en": {
        "tagline": "Rehearse the defense of your own work before you submit it.",
        "step1": "1. Upload your work",
        "upload": "File (.py, .ipynb, .md, .txt)",
        "paste": "…or paste the text",
        "extra": "Extra words to remove (your name, group), comma-separated",
        "extra_help": "Used only to clean the text in this session. Not saved.",
        "prepare": "Prepare the work",
        "privacy_note": "Your work is kept only in this browser session and is never saved. "
                        "Personal data is removed before anything is sent to the AI.",
        "removed_title": "Removed before sending to the AI",
        "removed_none": "No personal data found. Check the preview below.",
        "type": "Type", "value": "Removed text", "where": "Where",
        "loaded": "Loaded {n} parts, {chars:,} characters after cleaning.",
        "preview": "Preview: exactly what the AI will see",
        "model_line": "Answered by: {who}",
        "requests": "AI requests this session: {n}",
        "reset": "Start over",
        "not_grade": "This is a rehearsal, not a grade.",
        # step 2-3: questions and dialog
        "step2": "2. Defense rehearsal",
        "start": "Start the rehearsal",
        "rules": "The AI asks questions about YOUR work and never gives the answers. "
                 "Answer in your own words, as you would to a teacher. \"I don't know\" is a fine answer too.",
        "making_questions": "Reading your work and preparing questions… (up to 2 minutes)",
        "grading": "Reading your answer…",
        "q_of": "Question {i} of {n}",
        "based_on": "Based on: {refs}",
        "show_parts": "Show these parts of my work",
        "your_answer": "Your answer",
        "send": "Send answer",
        "empty_answer": "Write an answer (\"I don't know\" is OK).",
        "followup": "Follow-up question",
        "your_followup": "Your answer to the follow-up",
        "next": "Next question",
        "to_map": "Build my gap map",
        "level_title": "Level",
        "why": "Why",
        "quote": "From your answer",
        "reread_here": "Reread: {refs}",
        "restated": "You described what the code does, but not why. That does not count as an explanation yet.",
        "done_q": "Done: question {i}",
        # step 4: gap map
        "step3": "3. Your gap map",
        "making_map": "Building your gap map…",
        "summary": "Summary",
        "reread": "What to reread in your work",
        "details": "All questions, answers and reasons",
        "no_topics": "—",
        # extras
        "retry_weak": "Practice again: only my weak topics",
        "retry_none": "No weak topics, nothing to repeat.",
        "making_retry": "Preparing new questions on your weak topics…",
        "attempt": "Attempt {n}",
        "teacher_report": "Report for the teacher",
        "teacher_help": "A file with your answers (quotes) and the gap map. Download it only if you want to share it.",
        "download": "Download report (.md)",
    },
    "ru": {
        "tagline": "Отрепетируй защиту своей работы до сдачи.",
        "step1": "1. Загрузи свою работу",
        "upload": "Файл (.py, .ipynb, .md, .txt)",
        "paste": "…или вставь текст",
        "extra": "Что ещё вырезать (имя, группа), через запятую",
        "extra_help": "Используется только для очистки текста в этой сессии. Не сохраняется.",
        "prepare": "Подготовить работу",
        "privacy_note": "Работа хранится только в этой сессии браузера и никуда не сохраняется. "
                        "Личные данные вырезаются до отправки в ИИ.",
        "removed_title": "Вырезано перед отправкой в ИИ",
        "removed_none": "Личных данных не найдено. Проверь предпросмотр ниже.",
        "type": "Тип", "value": "Что вырезано", "where": "Где",
        "loaded": "Загружено частей: {n}, символов после очистки: {chars:,}.",
        "preview": "Предпросмотр: ровно то, что увидит ИИ",
        "model_line": "Ответила модель: {who}",
        "requests": "Запросов к ИИ за сессию: {n}",
        "reset": "Начать заново",
        "not_grade": "Это репетиция, а не оценка.",
        "step2": "2. Репетиция защиты",
        "start": "Начать репетицию",
        "rules": "ИИ задаёт вопросы по ТВОЕЙ работе и не даёт готовых ответов. "
                 "Отвечай своими словами, как преподавателю. «Не знаю» тоже нормальный ответ.",
        "making_questions": "Читаю работу и готовлю вопросы… (до 2 минут)",
        "grading": "Читаю ответ…",
        "q_of": "Вопрос {i} из {n}",
        "based_on": "Опирается на: {refs}",
        "show_parts": "Показать эти части моей работы",
        "your_answer": "Твой ответ",
        "send": "Отправить ответ",
        "empty_answer": "Напиши ответ (можно «не знаю»).",
        "followup": "Уточняющий вопрос",
        "your_followup": "Ответ на уточняющий вопрос",
        "next": "Следующий вопрос",
        "to_map": "Построить карту пробелов",
        "level_title": "Уровень",
        "why": "Почему",
        "quote": "Из твоего ответа",
        "reread_here": "Перечитай: {refs}",
        "restated": "Ты описал(а), что делает код, но не зачем. Пока это не засчитывается как объяснение.",
        "done_q": "Готово: вопрос {i}",
        "step3": "3. Твоя карта пробелов",
        "making_map": "Строю карту пробелов…",
        "summary": "Итог",
        "reread": "Что перечитать в своей работе",
        "details": "Все вопросы, ответы и обоснования",
        "no_topics": "—",
        "retry_weak": "Повторить только слабые темы",
        "retry_none": "Слабых тем нет, повторять нечего.",
        "making_retry": "Готовлю новые вопросы по слабым темам…",
        "attempt": "Попытка {n}",
        "teacher_report": "Отчёт для преподавателя",
        "teacher_help": "Файл с твоими ответами (цитатами) и картой пробелов. Скачай, только если сам(а) хочешь им поделиться.",
        "download": "Скачать отчёт (.md)",
    },
    "kk": {},  # filled in later
}

# Rubric levels, question kinds and Bloom levels (labels only; the keys come from the model).
LEVELS = {
    "en": {"understands": "I understand", "unsure": "Unsure", "not_explained": "Not explained"},
    "ru": {"understands": "Понимаю", "unsure": "Неуверенно", "not_explained": "Не объяснил(а)"},
}
KINDS = {
    "en": {"core": "Core of the work", "method": "Choice of method", "what_if": "What if…", "limitations": "Limitations"},
    "ru": {"core": "Суть работы", "method": "Выбор метода", "what_if": "Что, если…", "limitations": "Ограничения"},
}
BLOOM = {
    "en": {"understand": "Understand", "apply": "Apply", "analyze": "Analyze", "evaluate": "Evaluate"},
    "ru": {"understand": "Понимание", "apply": "Применение", "analyze": "Анализ", "evaluate": "Оценка"},
}
LEVEL_ICON = {"understands": "🟢", "unsure": "🟡", "not_explained": "🔴"}


def t(lang, key, **kw):
    text = T.get(lang, {}).get(key) or T["en"][key]
    return text.format(**kw) if kw else text


def label(table, lang, key):
    """Label from LEVELS / KINDS / BLOOM with English fallback."""
    return table.get(lang, {}).get(key) or table["en"].get(key, key)
