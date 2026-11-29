"""Interface strings. Add "kk" (Kazakh) here later: missing keys fall back to English."""

LANG_NAMES = {"ru": "Русский", "en": "English", "kk": "Қазақша"}

T = {
    "en": {
        "tagline": "Rehearse the defense of your own work before you submit it.",
        "lang": "Language",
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
        "reset": "Start over",
        "not_grade": "This is a rehearsal, not a grade.",
    },
    "ru": {
        "tagline": "Отрепетируй защиту своей работы до сдачи.",
        "lang": "Язык",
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
        "reset": "Начать заново",
        "not_grade": "Это репетиция, а не оценка.",
    },
    "kk": {},  # TODO: Kazakh translation
}


def t(lang, key, **kw):
    text = T.get(lang, {}).get(key) or T["en"][key]
    return text.format(**kw) if kw else text
