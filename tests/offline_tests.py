"""Offline tests: no API calls, no keys needed. Plain asserts, no pytest.

Run from the project folder:  python tests/offline_tests.py
Checks the parts that must never break: provider switching, personal data removal,
notebook parsing, refs/quotes validation and the hint guard.
"""
import json
import sys
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from oyan import llm, loader, privacy, providers, session  # noqa: E402

CONFIG = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))
passed = 0


def check(name, cond):
    global passed
    assert cond, name
    passed += 1
    print("ok  ", name)


# ---------- router: switching between keys, models, providers ----------
class FakeHTTPError(Exception):
    def __init__(self, code):
        self.status_code = code
        self.response = None


script = []  # what each next API call does
providers.call_openai_compatible = lambda base, key, model, s, u, t: script.pop(0)(f"groq/{key}")
providers.call_gemini = lambda key, model, s, u, t: script.pop(0)(f"{model}/{key}")


def fail(code):
    def f(who):
        raise FakeHTTPError(code)
    return f


def ok(who):
    return json.dumps({"who": who})


real_order = [(p["name"], m) for p, m, i, _ in
              llm.LLMRouter(CONFIG, {"keys": {"groq": ["g0"], "gemini": ["m0"]}})._targets()]
check("config: qwen comes right after gpt-oss and before Gemini",
      real_order[:3] == [("groq", "openai/gpt-oss-120b"), ("groq", "qwen/qwen3.8-27b"), ("gemini", "gemini-3.8-flash")])

# The router tests below use a fixed chain, so they don't break when config.toml changes.
import copy  # noqa: E402
TEST_CONFIG = copy.deepcopy(CONFIG)
for prov in TEST_CONFIG["providers"]:
    if prov["name"] == "groq":
        prov["models"] = ["openai/gpt-oss-120b"]
    if prov["name"] == "gemini":
        prov["models"] = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-2.5-flash"]
r = llm.LLMRouter(TEST_CONFIG, {"keys": {"groq": ["g0", "g1"], "gemini": ["m0", "m1"]}})
script[:] = [fail(429), ok]
check("429 on key0 -> key1 of the same model", r.ask_json("s", "u")["who"] == "groq/g1")
script[:] = [fail(413), fail(503), ok]
check("413 -> next; 503 skips the other key of that model", r.ask_json("s", "u")["who"] == "gemini-3.5-flash/m0")
script[:] = [lambda who: "not json", ok]
check("broken JSON -> exactly one retry", "who" in r.ask_json("s", "u"))
script[:] = [lambda who: "not json", lambda who: "{oops"]
try:
    r.ask_json("s", "u")
    check("broken JSON twice -> LLMError", False)
except llm.LLMError:
    check("broken JSON twice -> LLMError", True)
for p, model, i, _ in r._targets():
    r.blocked_until[(p["name"], model, i)] = time.time() + 999
r.blocked_until[("gemini", "gemini-2.5-flash", 1)] = time.time() + 3
script[:] = [ok]
check("everything paused -> one try on the earliest", r.ask_json("s", "u")["who"] == "gemini-2.5-flash/m1")
check("no unused fake calls left", not script)
check("JSON inside ``` fences is parsed", llm.parse_json('```json\n{"a": 1}\n```') == {"a": 1})

# ---------- personal data removal ----------
text = ("**Student:** Иван Петров  \nGroup: CS-2201\nmail ivan.p@uni.kz, tel +7 701 123 45 67\n"
        "Student ID: 220103045\nПетров wrote this.\nclass A:\n    name: str = 'x'\n    id: int = 0\nCOVID-19")
clean, removed = privacy.redact_parts([{"ref": "Part 1", "kind": "text", "text": text}])
out = clean[0]["text"]
check("name, group, e-mail, phone, ID removed",
      all(x not in out for x in ["Иван", "Петров", "CS-2201", "ivan.p@uni.kz", "701 123", "220103045"]))
check("code like `name: str` / `id: int = 0` is kept", "name: str = 'x'" in out and "id: int = 0" in out)
check("COVID-19 is not a group code", "COVID-19" in out)
check("student sees what was removed", {r["type"] for r in removed} >= {"name", "group", "email", "phone", "id"})
dd = "| Field | Meaning |\nName: SalePrice\nSalePrice is the target.\nИмя: Айгерим Нурлановна\nАйгерим сделала EDA."
clean2, _ = privacy.redact_parts([{"ref": "Part 1", "kind": "text", "text": dd}])
out2 = clean2[0]["text"]
check("'Name: SalePrice' (data dictionary) is NOT a person", out2.count("SalePrice") == 2)
check("'Имя: <full name>' is removed everywhere", "Айгерим" not in out2 and "Нурлановна" not in out2)

kk = "Аты-жөні: Әлия Серікқызы\nТобы: ВТ-2203\nСтуденттік билет: 230145678\nӘлия жұмысты жасады."
clean3, _ = privacy.redact_parts([{"ref": "Part 1", "kind": "text", "text": kk}])
out3 = clean3[0]["text"]
check("Kazakh labels: name, group, student card removed",
      all(x not in out3 for x in ["Әлия", "Серікқызы", "ВТ-2203", "230145678"]))

title = ("Выполнил: студент группы ИС-2101 Иван Сидоров\nПроверил: доцент Петрова А.С.\n"
         "Как писал Сидоров, модель Lasso лучше.\nTeacher: J.R. Smith\nTable A. Results, Figure 2. Pipeline, Section B.C. notes")
clean4, _ = privacy.redact_parts([{"ref": "Part 1", "kind": "text", "text": title}])
out4 = clean4[0]["text"]
check("title page: student and teacher names removed (with and without initials)",
      all(x not in out4 for x in ["Иван", "Сидоров", "Петрова", "Smith", "ИС-2101"]))
check("title page: normal words kept (Lasso, Table A., Pipeline)",
      all(x in out4 for x in ["Lasso", "Table A.", "Pipeline", "доцент"]))

# ---------- notebook loading ----------
nb = {"cells": [
    {"cell_type": "markdown", "source": ["# Title\n", "text"]},
    {"cell_type": "code", "source": "x = 1", "outputs": [{"data": {"image/png": "A" * 100000}}]},
    {"cell_type": "raw", "source": "raw"},
    {"cell_type": "code", "source": ""},
    {"cell_type": "code", "source": "print(x)"},
]}
parts = loader.load_work("lab.ipynb", json.dumps(nb).encode(), None)
check("outputs dropped, raw skipped", "AAAA" not in loader.render(parts) and "raw" not in loader.render(parts))
check("cell numbers match the notebook (empty cell keeps its number)", [p["ref"] for p in parts] == ["Cell 1", "Cell 2", "Cell 4"])
py = ("import numpy as np\n\n\ndef f(x):\n    return np.log1p(x)\n\n\n" + "# comment line\n" * 40 + "\n\ndef g():\n    pass\n").encode()
py_parts = loader.load_work("solution.py", py, None)
check(".py split into Part 1..N, kind=code", py_parts[0]["ref"] == "Part 1" and all(p["kind"] == "code" for p in py_parts))
txt = "Эссе о регрессии.\n\nВторой абзац.".encode("cp1251")
check(".txt in old Windows encoding (cp1251) is read", "регрессии" in loader.load_work("essay.txt", txt, None)[0]["text"])
check("pasted text works without a file", loader.load_work(None, None, "Мой текст")[0]["text"] == "Мой текст")
for bad in [("work.pdf", b"%PDF"), (None, None)]:
    try:
        loader.load_work(bad[0], bad[1], "" if bad[0] is None else None)
        check(f"clear error for {bad[0] or 'empty input'}", False)
    except loader.LoadError:
        check(f"clear error for {bad[0] or 'empty input'}", True)
sq_parts = [
    {"ref": "Cell 1", "kind": "markdown", "text": "## Cleaning\nWe fill NaN by area.\n\n**Glossary:**\n- **NaN:** a missing value\n- **Median:** middle value\n\n### Next"},
    {"ref": "Cell 2", "kind": "code", "text": "# ===== SECTION =====\n# fill by area\ndf['a'] = df.groupby('n')['a'].transform('median')  # better than global\n"
                                              "print(f'rows: {len(df)}',\n      'done')\nplt.figure(figsize=(8, 4))\nax.set_title('x')\ncols = ['a', 'b', 'c', 'd', 'e']\n"},
    {"ref": "Cell 3", "kind": "code", "text": "print('only output')"},
]
sq_text, sq_info = loader.squeeze(sq_parts)
check("squeeze: glossary out, the rest of markdown kept", "a missing value" not in sq_text and "We fill NaN by area." in sq_text and "### Next" in sq_text)
check("squeeze: print / plot / comment lines out, decision code kept",
      "print(" not in sq_text and "plt." not in sq_text and "SECTION" not in sq_text and "better than global" not in sq_text
      and "groupby('n')" in sq_text)
check("squeeze: long string lists shortened", "['a', 'b', 'c', ...+2]" in sq_text)
check("squeeze: every cell keeps its number (an emptied cell shows [...])",
      sq_text.count("[Cell ") == 3 and "[Cell 3 | code]\n[...]" in sq_text)
try:
    loader.check_length("x" * 100, 50)
    check("too long -> clear error", False)
except loader.LoadError as e:
    check("too long -> clear error", "too long" in str(e))
short, n_cut = loader.compact([{"ref": f"Cell {i}", "kind": "code", "text": "y" * 3000} for i in range(1, 11)], 5000)
check("shortened version fits and keeps every cell header", len(short) <= 5000 and short.count("[Cell ") == 10 and n_cut == 10)

# ---------- validation of model output ----------
known = {"Cell 1", "Cell 12"}
check("refs: normalised, unknown dropped", session._clean_refs(["cell 12 | code", "Cell 99", "Cell 12"], known) == ["Cell 12"])
check("refs: single string is not split into letters", session._clean_refs("Cell 12", known) == ["Cell 12"])
check("quote must really be in the answer", session.quote_in_answer("тест  был", "Чтобы тест был честным")
      and not session.quote_in_answer("утечка данных", "Чтобы тест был честным"))
check("'(e.g. ...)' hint brackets removed", session.strip_examples("Как изменится точность (например, R², RMSE)?") == "Как изменится точность?")
check("decision list keeps what/where, drops why",
      session.strip_reason("log(SalePrice) из-за асимметрии — Cell 20") == "log(SalePrice) — Cell 20")
check("mixed-script garbage detected", session.garbled("сипаттamadı") and not session.garbled("LotFrontage медианасы"))

class QuestionsRouter:
    def ask_json(self, *args, **kwargs):
        return {"questions": [{"kind": "limitations", "question": "L?"}, {"kind": "what_if", "question": "W?"},
                              {"kind": "core", "question": "C?"}, {"kind": "method", "question": "M?"}]}


qs = session.generate_questions(QuestionsRouter(), [{"ref": "Cell 1", "kind": "code", "text": "x"}], "w", "ru")
check("questions put in Bloom order, ids renumbered",
      [q["kind"] for q in qs] == ["core", "what_if", "method", "limitations"] and [q["id"] for q in qs] == [1, 2, 3, 4])

# ---------- hint guard ----------
q = {"question": "Ваш конвейер обучен только на обучающих данных. Какую проблему предотвращает такой подход?",
     "look_for": ["Определяет проблему утечки данных."]}
stems = session.hint_stems(q, ["Чтобы тест был честным."])
check("rubric word the student never used is a hint", session.leaked(["Не назвал утечку данных."], stems) == ["утечк"])
stems2 = session.hint_stems(q, ["Чтобы не было утечки данных."])
check("the same word is fine once the student used it", session.leaked(["Назвал утечку данных."], stems2) == [])
qa = {"question": "Why alpha = 0.001 for Lasso?", "look_for": ["альфа мәнінің әсері"]}
check("transliteration ('alpha' -> 'альфа') is not a hint", "альфа" not in session.hint_stems(qa, ["білмеймін"]))

# ---------- teacher report ----------
from oyan import report  # noqa: E402

ev = {"level": "unsure", "restates_code": False, "quote": "", "rationale": "R", "refs": ["Cell 1"],
      "followup": "F?", "model": "groq / m"}
rq = [{"id": 1, "kind": "core", "bloom": "understand", "question": "Q?", "refs": ["Cell 1"], "focus": "f",
       "look_for": ["SECRET_RUBRIC"],
       "answer1": "line one\nline two", "eval1": ev, "answer2": "a2", "eval2": ev}]
rmap = {"topics": [{"q": 1, "topic": "T", "level": "unsure", "evidence": "", "refs": ["Cell 1"]}],
        "reread": [{"ref": "Cell 1", "why": "W?"}], "summary": "S"}
for lang in ("ru", "en", "kk"):
    md = report.build([{"questions": rq, "map": rmap}], lang, {"groq / m"})
    low = md.lower()
    check(f"report ({lang}): teacher decides, no 'cheated' labels, multi-line answers quoted",
          "**" in md and "> line two" in md and "списано" not in low and "cheated" not in low and "copied" not in low
          and "SECRET_RUBRIC" not in md)

rq[0]["answer1"] = "<script>alert(1)</script>"
page = report.build_html([{"questions": rq, "map": rmap}], "ru", {"groq / m"})
check("HTML report: student text escaped, disclaimer present, no rubric",
      "<script>alert" not in page and "&lt;script&gt;" in page and "Решение всегда за преподавателем" in page
      and "SECRET_RUBRIC" not in page)

print(f"\nAll {passed} offline checks passed.")
