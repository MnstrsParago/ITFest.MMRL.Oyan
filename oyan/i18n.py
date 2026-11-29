"""Interface strings. Missing keys in a language fall back to English."""

LANG_NAMES = {"ru": "Русский", "en": "English", "kk": "Қазақша"}

T = {
    "en": {
        "tagline": "Rehearse the defense of your own work before you submit it.",
        "intro": "Rehearse the defense of your own work before you submit it: the AI asks questions about it, never gives ready answers, and at the end shows a gap map of what to reread.",
        "intro_privacy": "Your work is not saved; your name and group are removed before anything is sent to the AI.",
        "try_example": "Try on an example (AML Lab 1)",
        "step1": "1. Upload your work",
        "upload": "File (.py, .ipynb, .md, .txt)",
        "paste": "…or paste the text",
        "extra": "Extra words to remove (your name, group), comma-separated",
        "extra_help": "Used only to clean the text in this session. Not saved.",
        "prepare": "Prepare the work",
        "privacy_note": "Your work is kept only in the memory of this session and is never saved to disk. "
                        "Only the cleaned text goes to the AI model: personal data is removed before sending.",
        "removed_title": "Removed before sending to the AI",
        "removed_none": "No personal data found. Check the preview below.",
        "type": "Type", "value": "Removed text", "where": "Where",
        "loaded": "Loaded {n} parts, {chars:,} characters after cleaning.",
        "preview": "Preview: exactly what the AI will see",
        "model_line": "Answered by: {who}",
        "requests": "AI requests this session: {n}",
        "reset": "Start over",
        "not_grade": "This is a rehearsal, not a grade.",
        "kk_note": "",
        "rubric_title": "How answers are assessed",
        "rubric": "- 🟢 **I understand**: you explain the reason or meaning in your own words, consistent with your work.\n"
                  "- 🟡 **Unsure**: partly right, vague, or could be said about any work.\n"
                  "- 🔴 **Not explained**: no answer, wrong, or you only retell what the code does without saying why.\n\n"
                  "Each level comes with a reason, an exact quote from your answer and the parts of your work it is based on. "
                  "No scores: the AI can be wrong, so read the reason.",
        "compact_offer": "No available AI model accepted even the squeezed version right now ({full:,} characters). "
                         "You can get questions from a shortened version ({short:,} characters): every part keeps its "
                         "number and its beginning, {n_cut} long parts are cut and marked [...]. "
                         "Your answers will still be checked against the full parts. Or wait a minute and press Start again.",
        "squeeze_note": "For the questions the AI gets a squeezed version of your work ({short:,} of {full:,} characters): "
                        "all cells and their numbers stay; glossary definitions ({gloss:,} chars) and print / plot / comment lines "
                        "in code ({code_before:,} -> {code_after:,} chars) are left out. Your answers are checked against the full cells.",
        "squeeze_preview": "Show what the AI gets for the questions",
        "compact_preview": "Show the shortened version",
        "compact_btn": "Make questions from the shortened version",
        "compact_used": "Questions were made from a shortened version of the work (your choice). Grading uses the full parts.",
        "decisions": "What the AI noticed in your work",
        "decisions_help": "Key decisions in your work that the questions are built from (what was done and where). No answers here.",
        "plain": "Plain wording",
        "plain_help": "Shorter sentences and simpler words in questions and comments (e.g. if you study in a second language). Terms from your work stay.",
        "probe": "Check models (requests: {n})",
        "probing": "Checking which models answer now…",
        "status_title": "AI providers",
        "status_blocked": "paused (limit/overload)",
        "status_ready": "ready",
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
        "dont_know": "I don't know",
        "dont_know_text": "I don't know.",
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
        "download_html": "Download report (.html, to print)",
    },
    "ru": {
        "tagline": "Отрепетируй защиту своей работы до сдачи.",
        "intro": "Репетиция защиты своей работы до сдачи: ИИ задаёт вопросы именно по ней, не даёт готовых ответов, а в конце показывает карту пробелов — что перечитать.",
        "intro_privacy": "Работа не сохраняется, имя и группа вырезаются до отправки в ИИ.",
        "try_example": "Попробовать на примере (AML Lab 1)",
        "step1": "1. Загрузи свою работу",
        "upload": "Файл (.py, .ipynb, .md, .txt)",
        "paste": "…или вставь текст",
        "extra": "Что ещё вырезать (имя, группа), через запятую",
        "extra_help": "Используется только для очистки текста в этой сессии. Не сохраняется.",
        "prepare": "Подготовить работу",
        "privacy_note": "Работа хранится только в памяти этой сессии и не сохраняется на диск. "
                        "В модель ИИ уходит только очищенный текст: личные данные вырезаются до отправки.",
        "removed_title": "Вырезано перед отправкой в ИИ",
        "removed_none": "Личных данных не найдено. Проверь предпросмотр ниже.",
        "type": "Тип", "value": "Что вырезано", "where": "Где",
        "loaded": "Загружено частей: {n}, символов после очистки: {chars:,}.",
        "preview": "Предпросмотр: ровно то, что увидит ИИ",
        "model_line": "Ответила модель: {who}",
        "requests": "Запросов к ИИ за сессию: {n}",
        "reset": "Начать заново",
        "not_grade": "Это репетиция, а не оценка.",
        "rubric_title": "Как оценивается ответ",
        "rubric": "- 🟢 **Понимаю**: объясняешь причину или смысл своими словами, и это согласуется с твоей работой.\n"
                  "- 🟡 **Неуверенно**: частично верно, расплывчато или подходит к любой работе.\n"
                  "- 🔴 **Не объяснил(а)**: нет ответа, ошибка или только пересказ того, что делает код, без «зачем».\n\n"
                  "У каждого уровня есть обоснование, дословная цитата из твоего ответа и части работы, на которые он опирается. "
                  "Баллов нет: ИИ может ошибаться, поэтому читай обоснование.",
        "compact_offer": "Сейчас ни одна доступная модель ИИ не приняла даже сжатую версию ({full:,} символов). "
                         "Можно получить вопросы по сокращённой версии ({short:,} символов): у каждой части остаются номер "
                         "и начало, {n_cut} длинных частей обрезаны и помечены [...]. "
                         "Ответы всё равно будут проверяться по полным частям. Или подожди минуту и нажми «Начать» ещё раз.",
        "squeeze_note": "Для вопросов ИИ получает сжатую версию работы ({short:,} из {full:,} символов): "
                        "все ячейки и их номера на месте; убраны определения из глоссария ({gloss:,} симв.) и строки print / графиков / "
                        "комментариев в коде ({code_before:,} → {code_after:,} симв.). Ответы проверяются по полным ячейкам.",
        "squeeze_preview": "Показать, что ИИ получает для вопросов",
        "compact_preview": "Показать сокращённую версию",
        "compact_btn": "Сделать вопросы по сокращённой версии",
        "compact_used": "Вопросы сделаны по сокращённой версии работы (твой выбор). Оценка использует полные части.",
        "decisions": "Что ИИ увидел в твоей работе",
        "decisions_help": "Ключевые решения в работе, из которых построены вопросы (что сделано и где). Ответов здесь нет.",
        "plain": "Простые формулировки",
        "plain_help": "Короче предложения и проще слова в вопросах и комментариях (например, если учишься не на родном языке). Термины из твоей работы остаются.",
        "probe": "Проверить модели (запросов: {n})",
        "probing": "Проверяю, какие модели сейчас отвечают…",
        "status_title": "Провайдеры ИИ",
        "status_blocked": "на паузе (лимит/перегрузка)",
        "status_ready": "готов",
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
        "dont_know": "Не знаю",
        "dont_know_text": "Не знаю.",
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
        "download_html": "Скачать отчёт (.html, для печати)",
    },
    "kk": {
        "tagline": "Жұмысыңды тапсырмас бұрын оны қорғауды жаттықтыр.",
        "intro": "Жұмысыңды тапсырмас бұрын оны қорғауды жаттықтыр: ЖИ дәл сол жұмыс бойынша сұрақ қояды, дайын жауап бермейді, ал соңында олқылықтар картасын көрсетеді — нені қайта оқу керек.",
        "intro_privacy": "Жұмыс сақталмайды, аты-жөнің мен тобың ЖИ-ге жібермес бұрын өшіріледі.",
        "try_example": "Мысалда байқап көру (AML Lab 1)",
        "step1": "1. Жұмысыңды жүкте",
        "upload": "Файл (.py, .ipynb, .md, .txt)",
        "paste": "…немесе мәтінді қой",
        "extra": "Тағы не өшіру керек (аты-жөнің, тобың), үтір арқылы",
        "extra_help": "Тек осы сессияда мәтінді тазалау үшін қолданылады. Сақталмайды.",
        "prepare": "Жұмысты дайындау",
        "privacy_note": "Жұмысың тек осы сессияның жадында тұрады және дискіге сақталмайды. "
                        "ЖИ моделіне тек тазартылған мәтін жіберіледі: жеке деректер жібермес бұрын өшіріледі.",
        "removed_title": "ЖИ-ге жібермес бұрын өшірілді",
        "removed_none": "Жеке деректер табылмады. Төмендегі алдын ала көріністі тексер.",
        "type": "Түрі", "value": "Өшірілген мәтін", "where": "Қай жерде",
        "loaded": "Жүктелген бөліктер: {n}, тазалаудан кейінгі таңбалар: {chars:,}.",
        "preview": "Алдын ала көрініс: ЖИ дәл осыны көреді",
        "model_line": "Жауап берген модель: {who}",
        "requests": "Осы сессиядағы ЖИ сұраулары: {n}",
        "reset": "Қайта бастау",
        "not_grade": "Бұл баға емес, жаттығу.",
        "rubric_title": "Жауап қалай бағаланады",
        "rubric": "- 🟢 **Түсінемін**: себебін не мағынасын өз сөзіңмен түсіндіресің, бұл жұмысыңа сәйкес келеді.\n"
                  "- 🟡 **Сенімсіз**: ішінара дұрыс, бұлыңғыр немесе кез келген жұмысқа айтуға болады.\n"
                  "- 🔴 **Түсіндірмедім**: жауап жоқ, қате немесе код не істейтінін «не үшін» екенін айтпай қайталау ғана.\n\n"
                  "Әр деңгейдің негіздемесі, жауабыңнан дәл дәйексөз және жұмысыңның тиісті бөліктері бар. "
                  "Балл жоқ: ЖИ қателесуі мүмкін, сондықтан негіздемені оқы.",
        "compact_offer": "Қазір қолжетімді ЖИ модельдерінің ешқайсысы қысқартылған нұсқаны да қабылдамады ({full:,} таңба). "
                         "Қысқартылған нұсқа ({short:,} таңба) бойынша сұрақ алуға болады: әр бөліктің нөмірі мен басы "
                         "сақталады, {n_cut} ұзын бөлік қысқартылып, [...] белгісімен көрсетілген. "
                         "Жауаптарың бәрібір толық бөліктер бойынша тексеріледі. Немесе бір минут күтіп, «Бастау» батырмасын қайта бас.",
        "squeeze_note": "Сұрақтар үшін ЖИ жұмысыңның қысқартылған нұсқасын алады ({full:,} таңбадан {short:,}): "
                        "барлық ұяшықтар мен олардың нөмірлері сақталады; глоссарий анықтамалары ({gloss:,} таңба) және кодтағы "
                        "print / графиктер / түсініктеме жолдары ({code_before:,} → {code_after:,} таңба) алынып тасталады. "
                        "Жауаптарың толық ұяшықтар бойынша тексеріледі.",
        "squeeze_preview": "ЖИ сұрақтар үшін не алатынын көрсету",
        "compact_preview": "Қысқартылған нұсқаны көрсету",
        "compact_btn": "Қысқартылған нұсқа бойынша сұрақ жасау",
        "compact_used": "Сұрақтар жұмыстың қысқартылған нұсқасы бойынша жасалды (сенің таңдауың). Бағалау толық бөліктерді қолданады.",
        "decisions": "ЖИ жұмысыңнан нені байқады",
        "decisions_help": "Сұрақтар құрылған жұмысыңдағы негізгі шешімдер (не істелді және қай жерде). Мұнда жауап жоқ.",
        "plain": "Қарапайым тұжырымдар",
        "plain_help": "Сұрақтар мен түсініктемелерде қысқа сөйлемдер мен қарапайым сөздер (мысалы, ана тіліңде оқымасаң). Жұмысыңдағы терминдер сақталады.",
        "probe": "Модельдерді тексеру (сұраулар: {n})",
        "probing": "Қазір қай модельдер жауап беретінін тексеріп жатырмын…",
        "status_title": "ЖИ провайдерлері",
        "status_blocked": "үзілісте (лимит/жүктеме)",
        "status_ready": "дайын",
        "kk_note": "Қазақ тіліндегі сұрақтардың сапасы модельге байланысты. Түсініксіз болса, орыс не ағылшын тіліне ауыс.",
        "step2": "2. Қорғауды жаттықтыру",
        "start": "Жаттығуды бастау",
        "rules": "ЖИ СЕНІҢ жұмысың бойынша сұрақ қояды және дайын жауап бермейді. "
                 "Оқытушыға айтқандай, өз сөзіңмен жауап бер. «Білмеймін» деу де қалыпты жауап.",
        "making_questions": "Жұмысыңды оқып, сұрақтар дайындап жатырмын… (2 минутқа дейін)",
        "grading": "Жауабыңды оқып жатырмын…",
        "q_of": "{n} сұрақтың {i}-сі",
        "based_on": "Негізі: {refs}",
        "show_parts": "Жұмысымның осы бөліктерін көрсету",
        "your_answer": "Сенің жауабың",
        "send": "Жауапты жіберу",
        "dont_know": "Білмеймін",
        "dont_know_text": "Білмеймін.",
        "empty_answer": "Жауап жаз («білмеймін» деуге болады).",
        "followup": "Нақтылау сұрағы",
        "your_followup": "Нақтылау сұрағына жауап",
        "next": "Келесі сұрақ",
        "to_map": "Олқылықтар картасын құру",
        "level_title": "Деңгей",
        "why": "Неліктен",
        "quote": "Жауабыңнан",
        "reread_here": "Қайта оқы: {refs}",
        "restated": "Сен код не істейтінін сипаттадың, бірақ не үшін екенін айтпадың. Әзірге бұл түсіндіру болып есептелмейді.",
        "done_q": "Дайын: {i}-сұрақ",
        "step3": "3. Сенің олқылықтар картаң",
        "making_map": "Олқылықтар картасын құрып жатырмын…",
        "summary": "Қорытынды",
        "reread": "Жұмысыңда нені қайта оқу керек",
        "details": "Барлық сұрақтар, жауаптар және негіздемелер",
        "no_topics": "—",
        "retry_weak": "Тек әлсіз тақырыптарды қайталау",
        "retry_none": "Әлсіз тақырыптар жоқ, қайталайтын ештеңе жоқ.",
        "making_retry": "Әлсіз тақырыптар бойынша жаңа сұрақтар дайындап жатырмын…",
        "attempt": "{n}-әрекет",
        "teacher_report": "Оқытушыға арналған есеп",
        "teacher_help": "Жауаптарың (дәйексөздер) мен олқылықтар картасы бар файл. Өзің бөліскің келсе ғана жүктеп ал.",
        "download": "Есепті жүктеп алу (.md)",
        "download_html": "Есепті жүктеп алу (.html, басып шығаруға)",
    },
}

# Rubric levels, question kinds and Bloom levels (labels only; the keys come from the model).
LEVELS = {
    "en": {"understands": "I understand", "unsure": "Unsure", "not_explained": "Not explained"},
    "ru": {"understands": "Понимаю", "unsure": "Неуверенно", "not_explained": "Не объяснил(а)"},
    "kk": {"understands": "Түсінемін", "unsure": "Сенімсіз", "not_explained": "Түсіндірмедім"},
}
KINDS = {
    "en": {"core": "Core of the work", "method": "Choice of method", "what_if": "What if…", "limitations": "Limitations"},
    "ru": {"core": "Суть работы", "method": "Выбор метода", "what_if": "Что, если…", "limitations": "Ограничения"},
    "kk": {"core": "Жұмыстың мәні", "method": "Әдісті таңдау", "what_if": "Егер… болса", "limitations": "Шектеулер"},
}
BLOOM = {
    "en": {"understand": "Understand", "apply": "Apply", "analyze": "Analyze", "evaluate": "Evaluate"},
    "ru": {"understand": "Понимание", "apply": "Применение", "analyze": "Анализ", "evaluate": "Оценка"},
    "kk": {"understand": "Түсіну", "apply": "Қолдану", "analyze": "Талдау", "evaluate": "Бағалау"},
}
LEVEL_ICON = {"understands": "🟢", "unsure": "🟡", "not_explained": "🔴"}


def t(lang, key, **kw):
    text = T.get(lang, {}).get(key) or T["en"][key]
    return text.format(**kw) if kw else text


def label(table, lang, key):
    """Label from LEVELS / KINDS / BLOOM with English fallback."""
    return table.get(lang, {}).get(key) or table["en"].get(key, key)
