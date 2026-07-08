"""
Day 5, Session 2 -- Exercise 4: personalize responses for two different users.

Requires GITHUB_TOKEN + OPENROUTER_API_KEY.
Run: python -m eval.test_personalization
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.agentic_chain import run_agentic_turn
from src.profile_store import update_profile, get_profile, build_personalization_block, clear_profile

PRIYA = "priya_ex4"
RAHUL = "rahul_ex4"


def setup_profiles():
    clear_profile(PRIYA)
    clear_profile(RAHUL)
    update_profile(PRIYA, name="Priya", branch_interest="CSE",
                   detail_level="detailed", language="English")
    # Note: BVRIT does not actually offer Mechanical Engineering (see
    # docs/DAY5_SESSION2.md for how the chatbot handles this mismatch
    # gracefully) -- kept as-is here because the lab brief specifies
    # Rahul's interest as Mechanical.
    update_profile(RAHUL, name="Rahul", branch_interest="Mechanical",
                   detail_level="brief", language="English")


def ask_both(question: str):
    print(f"\n{'=' * 70}\nQUESTION: {question}\n{'=' * 70}")
    for user_id, label in [(PRIYA, "Priya (CSE, detailed)"), (RAHUL, "Rahul (Mechanical, brief)")]:
        profile = get_profile(user_id)
        block = build_personalization_block(profile)
        result = run_agentic_turn(question, personalization_block=block)
        print(f"\n--- {label} ---")
        print(f"System prompt personalization block:\n{block}\n")
        print(f"Answer: {result['answer']}")


if __name__ == "__main__":
    setup_profiles()
    ask_both("Tell me about my branch.")
    ask_both("What's the total 4-year cost?")
