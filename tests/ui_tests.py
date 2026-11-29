"""UI tests: drive app.py through Streamlit's AppTest with a FAKE model. No API calls, no keys used.

Run from the project folder:  python tests/ui_tests.py   (takes ~1-2 minutes)
Covers: upload + prepare (with background prefetch), the whole rehearsal (5 questions x 2 answers),
gap map, retry on weak topics, report, the shortened-work fallback and the gap-map retry button.
"""
import json
import sys
import time
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from oyan import loader, privacy, report  # noqa: E402
from oyan.llm import LLMError  # noqa: E402

APP = str(ROOT / "app.py")
KINDS = [("core", "understand"), ("method", "apply"), ("what_if", "analyze"), ("method", "analyze"), ("limitations", "evaluate")]

# A small synthetic notebook with personal data in it.
NOTEBOOK = json.dumps({"cells": [
    {"cell_type": "markdown", "source": "# Lab 1\n**Student:** Иван Петров\n**Group:** BDA-2406"},
    *[{"cell_type": "code", "source": f"# step {i}\nx{i} = {i} * 2\n" + "y = x\n" * 50,
       "outputs": [{"data": {"image/png": "A" * 5000}}]} for i in range(2, 21)],
]}).encode()


class FakeRouter:
    """Stands in for LLMRouter: answers by request purpose, counts requests."""
    last_used = "fake / model"

    def __init__(self, fail_long=False, fail_map_once=False, delay=0.0):
        self.requests = self.successes = 0
        self.used = {"fake / model"}
        self.fail_long, self.fail_map_once, self.delay = fail_long, fail_map_once, delay

    def status(self):
        return [("fake / model", False)]

    def ask_json(self, system, user, purpose=""):
        self.requests += 1
        self.last_system = system  # lets tests check language / plain-wording rules
        time.sleep(self.delay)
        if self.fail_long and len(user) > 30000:
            raise LLMError("All AI providers are unavailable right now")
        if purpose == "gap map" and self.fail_map_once:
            self.fail_map_once = False
            raise LLMError("map down")
        self.successes += 1
        if purpose == "questions":
            return {"decisions": ["step 2 — Cell 2"], "questions": [
                {"kind": k, "bloom": b, "question": f"Q{i}? (например, R2)", "refs": ["Cell 2", "Cell 99"],
                 "focus": f"topic {i}", "look_for": ["aspect"]} for i, (k, b) in enumerate(KINDS, 1)]}
        if purpose.startswith("grade"):
            return {"level": "understands", "restates_code": "q2" in purpose, "quote": "мой ответ",
                    "rationale": "ok", "refs": ["cell 2 | code"], "followup": "Почему?" if "r1" in purpose else ""}
        if purpose == "gap map":
            return {"topics": [{"q": 1, "topic": "T1", "evidence": "мой"}],
                    "reread": [{"ref": "Cell 2", "why": "Почему?"}, {"ref": "Cell 500", "why": "x"}], "summary": "S"}
        if purpose == "retry questions":
            return {"questions": [{"topic_id": 1, "kind": "method", "bloom": "apply", "question": "RQ?",
                                   "refs": ["Cell 2"], "focus": "f", "look_for": []}]}
        raise AssertionError(f"unexpected purpose {purpose}")


passed = 0


def check(name, cond):
    global passed
    assert cond, name
    passed += 1
    print("ok  ", name)


def preload(at, **values):
    """Put values into the app's session_state (AppTest has no .update())."""
    for k, v in values.items():
        at.session_state[k] = v


def new_app(router):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["router"] = router
    return at.run()


def button(at, prefix):
    return next(b for b in at.button if b.label.startswith(prefix))


def no_errors(at):
    assert not at.exception, at.exception


# ---------- 1. upload + prepare + prefetch + full rehearsal + map + retry + report ----------
router = FakeRouter(delay=1.0)
at = new_app(router)
at.file_uploader[0].upload("lab.ipynb", NOTEBOOK).run()
button(at, "Подготовить").click().run()
no_errors(at)
check("upload: name and group removed before anything else",
      {(r["type"], r["value"]) for r in at.session_state["removed"]} >= {("name", "Иван Петров"), ("group", "BDA-2406")})
check("upload: outputs dropped", "AAAA" not in at.session_state["work_text"])
time.sleep(1.5)  # the student reads the table while questions are made in the background
t0 = time.time()
button(at, "Начать репетицию").click().run()
no_errors(at)
check("prefetch: Start uses the background result (1 request, fast)", router.requests == 1 and time.time() - t0 < 1.0)
qs = at.session_state["questions"]
check("questions: unknown refs dropped, '(например…)' removed", qs[0]["refs"] == ["Cell 2"] and qs[0]["question"] == "Q1?")
for i in range(len(qs)):
    at.text_area[-1].set_value("мой ответ про шаг")
    button(at, "Отправить ответ").click().run()
    no_errors(at)
    at.text_area[-1].set_value("мой второй ответ")
    button(at, "Отправить ответ").click().run()
    no_errors(at)
    button(at, "Построить" if i == len(qs) - 1 else "Следующий").click().run()
    no_errors(at)
check("rehearsal: 12 requests for 5 questions", router.requests == 12)
check("code retelling is never 'understands'", at.session_state["questions"][1]["eval2"]["level"] == "unsure")
check("gap map shown with 'rehearsal, not a grade'", any("репетиция, а не оценка" in w.value for w in at.warning))
check("gap map: reread only real refs", [r["ref"] for r in at.session_state["gap_map"]["reread"]] == ["Cell 2"])
button(at, "Повторить только слабые темы").click().run()
no_errors(at)
at.text_area[-1].set_value("мой ответ")
button(at, "Отправить ответ").click().run()
at.text_area[-1].set_value("мой ответ")
button(at, "Отправить ответ").click().run()
button(at, "Построить").click().run()
no_errors(at)
check("retry: progress arrow on the map", any("→" in m.value for m in at.markdown))
attempts = at.session_state["attempts"] + [{"questions": at.session_state["questions"], "map": at.session_state["gap_map"]}]
md = report.build(attempts, "ru", router.used)
check("report: two attempts, teacher decides", md.count("## Попытка") == 2 and "Решение всегда за преподавателем" in md)

# ---------- 2. no model takes the whole work -> explicit shortened version ----------
parts, removed = privacy.redact_parts(loader.load_work("lab.ipynb", NOTEBOOK, None))
big = [{**p, "text": p["text"] * 20} for p in parts]  # make the work long
router2 = FakeRouter(fail_long=True)
at2 = AppTest.from_file(APP, default_timeout=60)
preload(at2, router=router2, parts=big, removed=removed, work_text=loader.render(big))
at2.run()
button(at2, "Начать репетицию").click().run()
no_errors(at2)
check("fallback: offer shown, nothing cut silently", any("сокращённой версии" in w.value for w in at2.warning)
      and "questions" not in at2.session_state)
button(at2, "Сделать вопросы").click().run()
no_errors(at2)
check("fallback: questions made only after the student's click", at2.session_state["compact_used"] is True)

# ---------- 3. gap map fails once -> retry button, no silent re-requests ----------
router3 = FakeRouter(fail_map_once=True)
at3 = AppTest.from_file(APP, default_timeout=60)
preload(at3, router=router3, parts=parts, removed=removed, work_text=loader.render(parts))
at3.run()
button(at3, "Начать репетицию").click().run()
for i in range(5):
    at3.text_area[-1].set_value("ответ")
    button(at3, "Отправить ответ").click().run()
    at3.text_area[-1].set_value("ответ")
    button(at3, "Отправить ответ").click().run()
    button(at3, "Построить" if i == 4 else "Следующий").click().run()
n = router3.requests
at3.run()
check("map failure: a plain rerun makes no new request", router3.requests == n)
button(at3, "Построить").click().run()
check("map failure: the button builds the map", "gap_map" in at3.session_state)

# ---------- 3a. expert path: "Try on an example" -> rehearsal starts at once ----------
router6 = FakeRouter()
at6 = new_app(router6)
check("first screen: intro line and privacy line",
      any("карту пробелов" in m.value for m in at6.markdown) and any("имя и группа вырезаются" in i.value for i in at6.info))
button(at6, "Попробовать на примере").click().run()
no_errors(at6)
check("example: rehearsal started with one click (first question shown)",
      "questions" in at6.session_state and at6.session_state["qi"] == 0 and router6.requests == 1
      and any(s.value == "Q1?" for s in at6.subheader))
check("example: no personal data in the demo work",
      all(w not in at6.session_state["work_text"] for w in ["Абданур", "Аязбек", "BDA-2406", "240887"]))

# ---------- 3b. "I don't know" is one click ----------
router5 = FakeRouter()
at5 = AppTest.from_file(APP, default_timeout=60)
preload(at5, router=router5, parts=parts, removed=removed, work_text=loader.render(parts))
at5.run()
button(at5, "Начать репетицию").click().run()
button(at5, "Не знаю").click().run()
no_errors(at5)
check("'Не знаю' button sends 'Не знаю.' as the answer", at5.session_state["questions"][0]["answer1"] == "Не знаю.")

# ---------- 4. Kazakh interface + plain wording reach the model ----------
router4 = FakeRouter()
at4 = AppTest.from_file(APP, default_timeout=60)
preload(at4, router=router4, parts=parts, removed=removed, work_text=loader.render(parts))
at4.run()
at4.sidebar.selectbox[0].set_value("kk").run()
at4.sidebar.toggle[0].set_value(True).run()
button(at4, "Жаттығуды бастау").click().run()
no_errors(at4)
check("Kazakh: interface in Kazakh, the model is asked to write in Kazakh",
      at4.header[0].value == "1. Жұмысыңды жүкте" and "Write every user-facing string in Kazakh" in router4.last_system)
check("plain wording: the rule is added to the request", "PLAIN WORDING MODE" in router4.last_system)
check("Kazakh: Bloom and kind labels in Kazakh", any("Жұмыстың мәні" in m.value for m in at4.markdown))

print(f"\nAll {passed} UI checks passed.")
