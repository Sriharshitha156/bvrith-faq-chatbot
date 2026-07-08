"""
Day 5, Session 3 -- Exercise 4: A/B test the grounding prompt.

Requires GITHUB_TOKEN + OPENROUTER_API_KEY.
Run: python -m eval.test_ab_grounding
"""
import json
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.agentic_chain import run_agentic_turn
from src.ab_testing import assign_version, get_prompt

QUESTIONS = [
    "What departments does BVRIT have?",
    "What is the annual tuition for CSE?",
    "What is BVRIT's placement percentage?",              # NOT published -- should refuse either way
    "Who is BVRIT's chairman?",
    "What is the library's DDC classification system?",
    "Does BVRIT offer a Mechanical Engineering branch?",   # it doesn't -- correct refusal test
    "What is the highest placement package on record?",
    "What are BVRIT's NAAC and NBA accreditation details?",
    "What hostel fee does BVRIT charge?",                  # not published -- should refuse
    "What is BVRIT's contact email?",
]


def has_citation(answer: str) -> bool:
    return "[" in answer and "]" in answer


def looks_like_refusal(answer: str) -> bool:
    lowered = answer.lower()
    return "don't have that" in lowered or "do not have that" in lowered or \
           "not have that specific information" in lowered


def main():
    results = []
    for i, q in enumerate(QUESTIONS * 2):  # 10 questions x 2 = 20 runs
        version = assign_version(seed=i)  # seeded for a reproducible demo run
        prompt = get_prompt(version)
        result = run_agentic_turn(q, system_prompt_override=prompt)
        row = {
            "question": q,
            "version": version,
            "answer": result["answer"],
            "has_citation": has_citation(result["answer"]),
            "refused": looks_like_refusal(result["answer"]),
        }
        results.append(row)
        print(f"[{version}] {q}\n  -> {result['answer'][:150]}\n")

    a_rows = [r for r in results if r["version"] == "A"]
    b_rows = [r for r in results if r["version"] == "B"]

    def pct(rows, key):
        return round(100 * sum(1 for r in rows if r[key]) / max(len(rows), 1), 1)

    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Version A ({len(a_rows)} runs): {pct(a_rows, 'has_citation')}% with citations, "
          f"{pct(a_rows, 'refused')}% refused")
    print(f"Version B ({len(b_rows)} runs): {pct(b_rows, 'has_citation')}% with citations, "
          f"{pct(b_rows, 'refused')}% refused")
    print(
        "\nQuestions 3 ('placement percentage') and 9 ('hostel fee') are NOT in the "
        "document, so a refusal is CORRECT for both. Question 6 ('Mechanical branch') "
        "should also refuse (BVRIT doesn't offer it). Any other refusal (e.g. on "
        "'contact email', which IS in the document) is an INCORRECT over-refusal -- "
        "check Version B's answers to those specifically for over-strictness."
    )

    out_path = os.path.join(os.path.dirname(__file__), "ab_test_results.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved full results to {out_path}")


if __name__ == "__main__":
    main()
