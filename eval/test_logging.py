"""
Day 5, Session 3 -- Exercise 1: run 5 queries, print the log, find the
slowest and most expensive.

Requires GITHUB_TOKEN + OPENROUTER_API_KEY.
Run: python -m eval.test_logging
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.agentic_chain import run_agentic_turn
from src.logging_wrapper import SESSION_LOG, session_summary

QUERIES = [
    "What departments does BVRIT have?",                       # short, RAG only
    "What's the total tuition for 4 years of B.Tech CSE?",     # RAG + tool
    "Hello, how are you?",                                      # trivial, no RAG
    "Tell me everything about accreditations, placements, and facilities.",  # long/complex
    "If I get a 15% scholarship, what's my annual CSE fee?",   # RAG + tool
]

if __name__ == "__main__":
    for q in QUERIES:
        run_agentic_turn(q)

    print("=" * 70)
    print("PER-CALL LOG")
    print("=" * 70)
    for entry in SESSION_LOG:
        print(entry)

    slowest = max(SESSION_LOG, key=lambda e: e["latency_seconds"])
    costliest = max(SESSION_LOG, key=lambda e: e["estimated_cost_usd"])
    print(f"\nSlowest call : {slowest['latency_seconds']}s -- "
          f"likely the longest/most complex prompt or largest retrieved context.")
    print(f"Costliest call: ${costliest['estimated_cost_usd']} -- "
          f"correlates with input_tokens={costliest['input_tokens']} "
          f"(usually the query with the most retrieved context or tool round-trips).")

    print("\n" + "=" * 70)
    print("SESSION SUMMARY")
    print("=" * 70)
    print(session_summary())
