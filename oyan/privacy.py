"""Remove personal data from the work BEFORE anything is sent to an API.

What is removed:
- e-mails, phone numbers (+7 ...), 12-digit IIN numbers;
- values after labels like "Student:", "Группа:", "ID:" (in RU / EN / KZ);
- group codes like BDA-2406;
- every other occurrence of a name found after a "Student:/Author:" label;
- any extra words the student typed in (e.g. their surname).

redact_parts() returns cleaned parts and a list of what was removed,
so the student can see it (transparency).
"""
import re

# label words -> placeholder. Matching is case-insensitive.
# Strong labels surely introduce a person. Weak ones ("Name:", "Имя:") also appear in data
# dictionaries ("Name: SalePrice"), so their value must look like a full name (2-4 words).
NAME_LABELS = (r"student(?:\s+name)?|author|full\s+name|студент(?:ка)?|автор|фио|выполнил(?:а|и)?|оқушы|білім\s+алушы|"
               r"аты-жөні|орындаған|"
               # the teacher's name is personal data too
               r"проверил(?:а)?|преподаватель|(?:научный\s+)?руководитель|teacher|instructor|supervisor|lecturer|"
               r"оқытушы|тексерген")
WEAK_NAME_LABELS = r"name|имя"
GROUP_LABELS = r"group|группа|топ|тобы"
ID_LABELS = r"student\s+id|id|student\s+no\.?|номер\s+студента|студенческий(?:\s+билет)?|студенттік(?:\s+билет)?|иин|iin|жсн"

# A label at the start of a line (may be inside markdown **bold** or a # comment),
# then ":" and the value up to end of line.
def _label_re(labels):
    return re.compile(
        rf"(?im)^(?P<pre>[ \t>*_#\-]*)(?P<label>{labels})(?P<mid>[*_ \t]*[:：][*_ \t]*)(?P<value>[^\n]*?\S)[ \t]*$"
    )

LABEL_RULES = [
    ("name", _label_re(NAME_LABELS), "[NAME]"),
    ("name_weak", _label_re(WEAK_NAME_LABELS), "[NAME]"),
    ("group", _label_re(GROUP_LABELS), "[GROUP]"),
    ("id", _label_re(ID_LABELS), "[ID]"),
]

PATTERN_RULES = [
    ("email", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[EMAIL]"),
    ("phone", re.compile(r"(?:\+7|8)[\s(-]*7\d{2}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}"), "[PHONE]"),
    ("id", re.compile(r"\b\d{12}\b"), "[ID]"),  # Kazakh IIN
    # Group codes: 2-5 capital letters, dash, 3-4 digits (BDA-2406, ИС-2301).
    ("group", re.compile(r"\b[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ]{2,5}-\d{3,4}\b"), "[GROUP]"),
    # Surname with two initials, both orders: "Иванов И.И.", "И. И. Иванов", "Smith J.R.".
    ("name", re.compile(r"\b[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ][a-zа-яёәғқңөұүһі]+\s+[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ]\.\s?[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ]\."), "[NAME]"),
    ("name", re.compile(r"(?<!\w)[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ]\.\s?[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ]\.\s?[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ][a-zа-яёәғқңөұүһі]+"), "[NAME]"),
]

WORD_RE = re.compile(r"[^\W\d_]{3,}")  # words of 3+ letters (any alphabet)

# A value is only removed if it looks right, so code like `name: str` or
# `id: int` is left alone. Names: 1-4 capitalised words. Group / ID: has a digit.
NAME_VALUE_RE = re.compile(r"^[^\W\d_][^\W\d_.'-]*\.?(?:[ 	]+[^\W\d_][^\W\d_.'-]*\.?){0,3}(?:[ 	]*[,;].*)?$")


# A word that can be part of a person's name: Capital + lowercase letters ("Иван", "Petrov").
# Code names like "SalePrice" or "LotFrontage" don't match, so they are never replaced everywhere.
NAME_WORD_RE = re.compile(r"^[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ][a-zа-яёәғқңөұүһі]{2,}$")
# 2-3 such words in a row inside a longer label value ("студент группы ИС-2101 Иван Иванов").
NAME_RUN_RE = re.compile(r"[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ][a-zа-яёәғқңөұүһі]{2,}(?:\s+[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ][a-zа-яёәғқңөұүһі]{2,}){1,2}")


def _looks_valid(kind, value):
    value = value.strip("*_ 	")
    if kind == "name_weak":
        words = re.split(r"[,;]", value)[0].split()
        return 2 <= len(words) <= 4 and all(NAME_WORD_RE.match(w) for w in words)
    if kind == "name":
        return bool(NAME_VALUE_RE.match(value)) and value[:1].isupper()
    if "=" in value or "(" in value:
        return False  # looks like code, e.g. `id: int = 0`
    if kind == "id":
        return bool(re.search(r"\d{4,}", value))  # student IDs are long numbers
    return any(ch.isdigit() for ch in value)  # group, e.g. BDA-2406


def _find_names(texts):
    """Collect name words that appear after a name label, e.g. 'Абданур', 'Аязбек'."""
    names = set()
    for t in texts:
        for kind, rx, _ in LABEL_RULES[:2]:  # strong and weak name labels
            for m in rx.finditer(t):
                if _looks_valid(kind, m.group("value")):
                    # only the name itself (not what follows a comma), only name-like words
                    words = WORD_RE.findall(re.split(r"[,;]", m.group("value"))[0])
                    names.update(w for w in words if NAME_WORD_RE.match(w))
                elif kind == "name":
                    # "Выполнил: студент группы ИС-2101 Иван Иванов": the value is not a clean name,
                    # but a strong label is followed by one. Take 2-3 capitalised words in a row.
                    for run in NAME_RUN_RE.findall(m.group("value")):
                        names.update(run.split())
    return names


def redact_text(text, names, removed):
    for kind, rx, ph in LABEL_RULES:
        def repl(m, kind=kind, ph=ph):
            if not _looks_valid(kind, m.group("value")):
                return m.group(0)
            removed.append({"type": "name" if kind == "name_weak" else kind, "value": m.group("value").strip("*_ ")})
            return f"{m.group('pre')}{m.group('label')}{m.group('mid')}{ph}"
        text = rx.sub(repl, text)
    for kind, rx, ph in PATTERN_RULES:
        def repl(m, kind=kind, ph=ph):
            removed.append({"type": kind, "value": m.group(0)})
            return ph
        text = rx.sub(repl, text)
    for name in sorted(names, key=len, reverse=True):
        rx = re.compile(rf"\b{re.escape(name)}\b", re.I)
        def repl(m):
            removed.append({"type": "name", "value": m.group(0)})
            return "[NAME]"
        text = rx.sub(repl, text)
    return text


def redact_parts(parts, extra_terms=""):
    """Return (clean_parts, removed). extra_terms: comma-separated words to remove."""
    names = _find_names(p["text"] for p in parts)
    names.update(w.strip() for w in extra_terms.split(",") if len(w.strip()) >= 2)
    removed = []
    clean = []
    for p in parts:
        before = len(removed)
        new_text = redact_text(p["text"], names, removed)
        for r in removed[before:]:
            r["where"] = p["ref"]
        clean.append({**p, "text": new_text})
    return clean, removed
