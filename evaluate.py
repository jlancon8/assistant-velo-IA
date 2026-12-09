import json
from datetime import date, timedelta

from src.assistant.llm import ask_llm
import sys

version = sys.argv[1] if len(sys.argv) > 1 else "v3"
questions_file = sys.argv[2] if len(sys.argv) > 2 else "eval_questions.json"

def expected_date(case):
    today = date.today()
    if "date" in case:
        return case["date"]
    if "date_offset" in case:
        return (today + timedelta(days=case["date_offset"])).isoformat()
    if "weekday" in case:
        ahead = (case["weekday"] - today.weekday()) % 7 or 7
        return (today + timedelta(days=ahead)).isoformat()
    return None



with open(questions_file, encoding="utf-8") as f:
    cases = json.load(f)

results = []
for case in cases:
    answer, calls = ask_llm(case["question"], prompt_version=version)
    called = {c["tool"] for c in calls}

    tools_ok = called == set(case["expected_tools"])

    args_ok = True
    exp_date = expected_date(case)
    for c in calls:
        got_date = c["arguments"].get("date_prevision")
        if exp_date and got_date is not None and got_date != exp_date:
            args_ok = False
        if c["tool"] == "find_counter" and case.get("street"):
            if case["street"].lower() not in c["arguments"].get("street_name", "").lower():
                args_ok = False

    results.append({
        "question": case["question"],
        "expected_tools": case["expected_tools"],
        "called_tools": sorted(called),
        "tools_ok": tools_ok,
        "args_ok": args_ok,
        "answer": answer,
    })
    print(f"[{'OK' if tools_ok and args_ok else 'KO'}] {case['question']}")
    if not tools_ok:
        print(f"     attendu {sorted(case['expected_tools'])} / obtenu {sorted(called)}")
    if not args_ok:
        print(f"     arguments incorrects : {[(c['tool'], c['arguments']) for c in calls]}")

n = len(results)
print(f"\nBons outils : {sum(r['tools_ok'] for r in results)}/{n}")
print(f"Bons arguments : {sum(r['args_ok'] for r in results)}/{n}")
print(f"Cas parfaits : {sum(r['tools_ok'] and r['args_ok'] for r in results)}/{n}")

nom = questions_file.replace(".json", "")
with open(f"eval_results_{version}_{nom}.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)