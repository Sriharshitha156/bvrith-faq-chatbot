"""
Day 5, Session 2 -- Exercise 2: handle a 30-turn conversation.

Runs the same long question sequence two ways:
  (a) raw unbounded history (every turn kept verbatim -- Day 4/Ex1 style)
  (b) ConversationMemory (src/memory.py), which auto-summarizes every
      SUMMARIZE_EVERY_N_TURNS turns and keeps only the last
      SHORT_TERM_TURNS_VERBATIM verbatim

...then asks a final "recall" question that depends on something stated
in turn 1, and reports the raw token estimate at the same point in the
conversation for both strategies.

Requires GITHUB_TOKEN + OPENROUTER_API_KEY.
Run: python -m eval.test_long_conversation
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.agentic_chain import run_agentic_turn
from src.memory import ConversationMemory, _rough_token_count

QUESTIONS = [
    "My name is Priya and I'm interested in CSE.",
    "What B.Tech branches does BVRIT offer?",
    "What is the annual tuition for CSE?",
    "What is the annual tuition for ECE?",
    "What is the annual tuition for EEE?",
    "What accreditations does BVRIT have?",
    "What is BVRIT's vision statement?",
    "Who founded BVRIT?",
    "What is the eligibility for admission?",
    "Which entrance exams are accepted?",
    "What is the EAMCET institution code?",
    "Tell me about the placement statistics for the 2021-2025 batch.",
    "What is the highest placement package on record?",
    "Which companies recruit from BVRIT?",
    "Tell me about the library facilities.",
    "What are the library's opening hours?",
    "What other campus facilities are available?",
    "Tell me about the CSE department's faculty strength.",
    "What research areas do CSE faculty specialize in?",
    "What is BVRIT's contact email?",
    "What is BVRIT's contact phone number?",
    "What is BVRIT's address?",
    "Does BVRIT have hostel facilities?",
    "What special centres does BVRIT have, like WISE or GSAC?",
    "What foreign languages are offered?",
]

RECALL_QUESTION = "What's my name and which branch was I originally interested in?"


def run_without_summarization():
    history: list[dict] = []
    for q in QUESTIONS:
        result = run_agentic_turn(q, history=history)
        history.append({"role": "user", "content": q})
        history.append({"role": "assistant", "content": result["answer"]})

    final = run_agentic_turn(RECALL_QUESTION, history=history)
    token_estimate = _rough_token_count(
        "".join(m["content"] for m in history)
    )
    return final["answer"], token_estimate


def run_with_summarization():
    memory = ConversationMemory()
    for q in QUESTIONS:
        result = run_agentic_turn(q, history=memory.as_prompt_history())
        memory.add_turn("user", q)
        memory.add_turn("assistant", result["answer"])

    final = run_agentic_turn(RECALL_QUESTION, history=memory.as_prompt_history())
    token_estimate = memory.raw_token_estimate()
    return final["answer"], token_estimate, memory.running_summary


if __name__ == "__main__":
    print("=" * 70)
    print("EXERCISE 2 -- 30-turn conversation, no summarization")
    print("=" * 70)
    answer_no_summary, tokens_no_summary = run_without_summarization()
    print(f"Final recall answer: {answer_no_summary}")
    print(f"Raw token estimate at end of conversation: {tokens_no_summary}")
    print(f"[check] recalls 'Priya' and 'CSE': "
          f"{'PASS' if 'priya' in answer_no_summary.lower() and 'cse' in answer_no_summary.lower() else 'FAIL / DEGRADED'}")

    print("\n" + "=" * 70)
    print("EXERCISE 2 -- 30-turn conversation, WITH summarization")
    print("=" * 70)
    answer_summary, tokens_summary, running_summary = run_with_summarization()
    print(f"Running summary at end: {running_summary}")
    print(f"Final recall answer: {answer_summary}")
    print(f"Token estimate at end of conversation: {tokens_summary}")
    print(f"[check] recalls 'Priya' and 'CSE': "
          f"{'PASS' if 'priya' in answer_summary.lower() and 'cse' in answer_summary.lower() else 'FAIL / DEGRADED'}")

    print("\n" + "=" * 70)
    print(f"TOKEN COMPARISON: no-summary={tokens_no_summary} vs "
          f"with-summary={tokens_summary} "
          f"({100 * (1 - tokens_summary / max(tokens_no_summary, 1)):.0f}% reduction)")
    print("=" * 70)
