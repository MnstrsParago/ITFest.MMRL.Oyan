"""Check the grader on answers whose level we know in advance.

Usage (from the project folder):
  python tools/eval_grading.py STATE.json CASES.json [--lang ru]

STATE.json: {"parts": [...], "questions": [...]} saved after question generation.
CASES.json: [{"q": 1, "answer": "...", "expected": "understands", "restates": false}, ...]
  Add "answer2" to a case to also answer the real follow-up; then "expected" is the final level.
  "expected" may also be a list of acceptable levels, e.g. ["unsure", "not_explained"].

Prints agreement with the expected level and whether code-retelling was detected.
Uses real API requests (one per case), so keep the case list short.
"""
import json
import sys
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from oyan import session  # noqa: E402
from oyan.llm import LLMRouter  # noqa: E402

ORDER = {"not_explained": 0, "unsure": 1, "understands": 2}


def main():
    state = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    cases = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    lang = sys.argv[sys.argv.index("--lang") + 1] if "--lang" in sys.argv else "ru"
    cfg = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))
    sec = tomllib.loads((ROOT / ".streamlit" / "secrets.toml").read_text(encoding="utf-8"))
    router = LLMRouter(cfg, sec)
    parts, questions = state["parts"], state["questions"]

    exact = near = restates_ok = restates_total = 0
    for c in cases:
        q = dict(questions[c["q"] - 1])
        e = session.evaluate(router, parts, q, c["answer"], lang, 1)
        if "answer2" in c:
            # Two-round case: answer the real follow-up, "expected" is the FINAL level.
            time.sleep(6)
            q.update(answer1=c["answer"], eval1=e, answer2=c["answer2"])
            print(f"     round 1: {e['level']}; follow-up: {e['followup']}")
            e = session.evaluate(router, parts, q, c["answer2"], lang, 2)
            e["followup"] = "(final)"
        expected = c["expected"] if isinstance(c["expected"], list) else [c["expected"]]
        hit = e["level"] in expected
        close = hit or min(abs(ORDER[e["level"]] - ORDER[x]) for x in expected) == 1
        exact += hit
        near += close
        if "restates" in c:
            restates_total += 1
            restates_ok += e["restates_code"] == c["restates"]
        mark = "OK  " if hit else ("~1  " if close else "MISS")
        print(f"{mark} Q{c['q']} expected={'/'.join(expected):<22} got={e['level']:<13} restates={e['restates_code']}"
              f"\n     answer: {c['answer'][:90]}\n     reason: {e['rationale']}\n     follow-up: {e['followup']}")
        time.sleep(6)  # stay under Groq's tokens-per-minute limit

    n = len(cases)
    print(f"\nExact level: {exact}/{n} ({exact / n:.0%}); within one level: {near}/{n} ({near / n:.0%})")
    if restates_total:
        print(f"Code-retelling detected correctly: {restates_ok}/{restates_total}")
    print(f"Requests: {router.requests} (OK {router.successes}), models: {sorted(router.used)}")


if __name__ == "__main__":
    main()
