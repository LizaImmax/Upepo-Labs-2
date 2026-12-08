"""Scores the assistant on eval.json: questions with facts the answer must
contain, and questions it must refuse. Usage: python eval.py"""
import contextlib, io, json
import rag

REFUSAL = "I don't know"
cases = json.load(open("eval.json"))
passed = 0
for case in cases:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rag.ask(case["question"])
    answer = out.getvalue()
    if case.get("must_refuse"):
        ok = REFUSAL in answer
        why = "refused" if ok else "answered instead of refusing"
    else:
        missing = [f for f in case["must_include"] if f.lower() not in answer.lower()]
        cited = "[" in answer and ".md" in answer
        ok = not missing and cited and REFUSAL not in answer
        why = "ok" if ok else (f"missing {missing}" if missing else ("no citation" if not cited else "refused"))
    passed += ok
    print(f"{'PASS' if ok else 'FAIL'}  {case['question'][:60]:<60}  {why}")
print(f"\nScore: {passed}/{len(cases)}")
