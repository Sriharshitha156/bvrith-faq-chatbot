"""
Day 5, Session 2 -- Exercise 3: persistent memory across sessions.

Simulates two separate app runs for the same user_id, using
src/profile_store.py as the persistence layer (no in-memory state is shared
between "session 1" and "session 2" here -- only the JSON file on disk is).

Requires GITHUB_TOKEN + OPENROUTER_API_KEY.
Run: python -m eval.test_persistent_memory
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.agentic_chain import run_agentic_turn
from src.profile_store import get_profile, update_profile, build_personalization_block, clear_profile

USER_ID = "priya_demo"


def session_1():
    print("=" * 70)
    print("SESSION 1")
    print("=" * 70)
    clear_profile(USER_ID)  # start clean for a reproducible demo
    profile = get_profile(USER_ID)

    turns = [
        "My name is Priya and I'm interested in B.Tech CSE.",
        "I prefer detailed answers in English.",
    ]
    history = []
    for q in turns:
        block = build_personalization_block(profile)
        result = run_agentic_turn(q, history=history, personalization_block=block)
        print(f"User: {q}\nBot: {result['answer']}\n")
        history.append({"role": "user", "content": q})
        history.append({"role": "assistant", "content": result["answer"]})

    # End-of-session update: extract what we learned into the persistent profile.
    update_profile(USER_ID, name="Priya", branch_interest="CSE",
                   detail_level="detailed", language="English",
                   new_topics=["admissions", "cse"])
    print("[Session 1 closed -- profile saved to disk]\n")


def session_2():
    print("=" * 70)
    print("SESSION 2 (new process/app start -- no in-memory state carried over)")
    print("=" * 70)
    profile = get_profile(USER_ID)  # loaded fresh from disk
    block = build_personalization_block(profile)
    print(f"[Loaded profile from disk]: {profile}\n")

    q1 = "What's the fee for the branch I'm interested in?"
    result1 = run_agentic_turn(q1, personalization_block=block)
    print(f"User: {q1}\nBot: {result1['answer']}\n")
    check1 = "cse" in result1["answer"].lower() or any(
        c.lower() in result1["answer"].lower() for c in ["120,000", "120000"]
    )
    print(f"[check] answered with CSE's fee without being told CSE again: "
          f"{'PASS' if check1 else 'REVIEW'}\n")

    q2 = "What's my name?"
    result2 = run_agentic_turn(q2, personalization_block=block)
    print(f"User: {q2}\nBot: {result2['answer']}\n")
    check2 = "priya" in result2["answer"].lower()
    print(f"[check] recalls the name 'Priya': {'PASS' if check2 else 'FAIL'}")


if __name__ == "__main__":
    session_1()
    session_2()
