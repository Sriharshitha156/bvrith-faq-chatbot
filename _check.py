import json
data = json.load(open("eval/results.json", encoding="utf-8"))
for r in data["results"]:
    a = r["actual_answer"][:150]
    print(f"{r['id']} ({r['dimension']}) | {r['verdict']} | {a}")
