"""
Day 5, Session 2 -- Exercise 1: fix the multi-turn failure.

Runs the exact 5-turn script from the brief and checks the pass criteria:
  Turn 2 answers about CSE (first branch listed).
  Turn 3 gives CSE's fee.
  Turn 5 says "Priya" and "CSE".

Requires GITHUB_TOKEN + OPENROUTER_API_KEY.
Run: python -m eval.test_multiturn
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.agentic_chain import run_agentic_turn

SCRIPT = [
    "What B.Tech branches does BVRIT offer?",
    "Tell me more about the first one.",
    "What's the fee for that branch?",
    "My name is Priya.",
    "What's my name and which branch was I asking about?",
]


def main():
    history: list[dict] = []
    print("=" * 70)
    print("EXERCISE 1 -- 5-turn multi-turn test")
    print("=" * 70)
    for i, question in enumerate(SCRIPT, 1):
        result = run_agentic_turn(question, history=history)
        print(f"\nTurn {i}: {question}")
        print(f"  -> {result['answer']}")
        history.append({"role": "user", "content": question})
        history.append({"role": "assistant", "content": result["answer"]})

        if i == 2:
            ok = "cse" in result["answer"].lower()
            print(f"  [check] mentions CSE: {'PASS' if ok else 'FAIL'}")
        if i == 3:
            ok = "cse" in result["answer"].lower() and any(ch.isdigit() for ch in result["answer"])
            print(f"  [check] gives a CSE fee figure: {'PASS' if ok else 'FAIL'}")
        if i == 5:
            ok = "priya" in result["answer"].lower() and "cse" in result["answer"].lower()
            print(f"  [check] recalls name + branch: {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    main()
