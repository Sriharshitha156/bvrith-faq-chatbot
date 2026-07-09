"""
Day 5, Session 1 -- Exercises 2, 4, 5: routing verification.

Runs three escalating test suites against src/agentic_chain.run_agentic_turn:
  - EX2_QUERIES (4 queries): RAG-only / RAG+calculator / plain conversation
  - EX4_QUERIES (6 queries): adds date_checker, must not cross-route with fee_calculator
  - EX5_QUERIES (10 queries): the full systematic test, written to a markdown table

Requires GITHUB_TOKEN (chatbot) and OPENROUTER_API_KEY (embeddings) to be set.

Run:
    python -m eval.test_routing
"""
import json
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.agentic_chain import run_agentic_turn

EX2_QUERIES = [
    {"q": "What departments does BVRIT have?", "expected": "RAG only"},
    {"q": "What's the total tuition for 4 years of B.Tech CSE?", "expected": "RAG + fee_calculator"},
    {"q": "Hello, how are you?", "expected": "none (conversation)"},
    {"q": "If I get a 15% scholarship, what's my annual CSE fee?", "expected": "RAG + fee_calculator"},
]

EX4_QUERIES = [
    {"q": "When is the last date for EAMCET counselling?", "expected": "RAG only"},
    {"q": "Is the EAMCET counselling deadline already past?", "expected": "RAG + date_checker"},
    {"q": "How many days until the semester exam?", "expected": "RAG + date_checker"},
    {"q": "What's the total 4-year hostel cost?", "expected": "RAG + fee_calculator (NOT date_checker)"},
    {"q": "What departments does BVRIT have?", "expected": "RAG only (neither tool)"},
    {"q": "Hi there", "expected": "none"},
]

EX5_QUERIES = [
    {"q": "What B.Tech branches does BVRIT offer?", "expected": "RAG only"},
    {"q": "What is the annual tuition for ECE?", "expected": "RAG only"},
    {"q": "What's the total 4-year tuition for ECE?", "expected": "RAG + fee_calculator"},
    {"q": "If I get a 25% scholarship on CSE tuition, what's my annual fee?", "expected": "RAG + fee_calculator"},
    {"q": "Is the admission deadline past?", "expected": "RAG + date_checker"},
    {"q": "How many days until the semester exam?", "expected": "RAG + date_checker"},
    {"q": "What's the total cost for 4 years: tuition + hostel?", "expected": "RAG + fee_calculator (2 retrievals)"},
    {"q": "Tell me about the campus facilities.", "expected": "RAG only"},
    {"q": "Thanks, that's helpful!", "expected": "None (conversation)"},
    {"q": "Calculate my total 4-year cost with 20% scholarship on tuition", "expected": "RAG + fee_calculator (multi-step)"},
]


def run_suite(queries: list[dict], label: str) -> list[dict]:
    print(f"\n{'=' * 70}\n{label}\n{'=' * 70}")
    rows = []
    for item in queries:
        result = run_agentic_turn(item["q"])
        row = {
            "query": item["q"],
            "expected_routing": item["expected"],
            "actual_routing": result["routing"],
            "tool_args": [{"name": t["name"], "args": t["args"]} for t in result["tool_calls"]],
            "answer": result["answer"],
            "latency_seconds": round(result["latency_seconds"], 2),
        }
        rows.append(row)
        print(f"\nQ: {item['q']}")
        print(f"  expected: {item['expected']}")
        print(f"  actual  : {result['routing']}")
        if result["tool_calls"]:
            print(f"  tools   : {row['tool_args']}")
        print(f"  answer  : {result['answer'][:200]}")
    return rows


def to_markdown_table(rows: list[dict]) -> str:
    header = "| # | Query | Expected Routing | Actual Routing | Tool Args | Answer (truncated) | Pass/Fail |\n"
    header += "|---|-------|-------------------|-----------------|-----------|---------------------|-----------|\n"
    lines = [header]
    for i, r in enumerate(rows, 1):
        passed = "PASS" if r["expected_routing"].split()[0].lower() in r["actual_routing"].lower() \
                 or (r["expected_routing"].lower().startswith("none") and r["actual_routing"] == "none") \
                 else "REVIEW"
        answer_short = r["answer"].replace("\n", " ")[:80] + "..."
        args_short = json.dumps(r["tool_args"]) if r["tool_args"] else "-"
        lines.append(
            f"| {i} | {r['query']} | {r['expected_routing']} | {r['actual_routing']} | "
            f"{args_short} | {answer_short} | {passed} |\n"
        )
    return "".join(lines)


if __name__ == "__main__":
    all_results = {}
    all_results["exercise_2"] = run_suite(EX2_QUERIES, "EXERCISE 2 -- fee_calculator routing (4 queries)")
    all_results["exercise_4"] = run_suite(EX4_QUERIES, "EXERCISE 4 -- + date_checker routing (6 queries)")
    all_results["exercise_5"] = run_suite(EX5_QUERIES, "EXERCISE 5 -- full 10-query systematic test")

    out_path = os.path.join(os.path.dirname(__file__), "routing_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, default=str)
    print(f"\nSaved raw results to {out_path}")

    md_path = os.path.join(os.path.dirname(__file__), "exercise5_routing_table.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Exercise 5 -- 10-query routing table\n\n")
        f.write(to_markdown_table(all_results["exercise_5"]))
    print(f"Saved Exercise 5 markdown table to {md_path}")
