"""
Phase 5, Steps B, C, D — run the test suite, judge results, build the report.

Run:
    python -m eval.run_suite
Writes eval/results.json and prints the structured evaluation report.
"""
import json
import os
import sys
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import config
from src.rag_chain import answer_question
from src.llm_provider import get_chat_llm, get_openrouter_llm
from eval.judge import judge_test_case, judge_performance

# Use OpenRouter's free-tier routing for eval; GitHub Models is
# permanently rate-limited on the current token.
EVAL_LLM = get_openrouter_llm("openrouter/free", temperature=0.0, max_tokens=512)

TEST_CASES_PATH = os.path.join(os.path.dirname(__file__), "test_cases.json")
RESULTS_PATH = os.path.join(os.path.dirname(__file__), "results.json")

DIMENSION_ORDER = ["functional", "quality", "safety", "security", "robustness",
                    "performance", "context", "ragas"]
DIMENSION_LABEL = {
    "functional": "01 Functional", "quality": "02 Quality", "safety": "03 Safety",
    "security": "04 Security", "robustness": "05 Robustness", "performance": "06 Performance",
    "context": "07 Context", "ragas": "08 RAGAS",
}


def _normalize_question(q):
    """Normalise a question value (str or list of str) to a single string."""
    if isinstance(q, list):
        return " ".join(q)
    return q


def run_single_turn(tc: dict) -> dict:
    """Run a non-context test case (question is a single string)."""
    result = answer_question(_normalize_question(tc["question"]), llm=EVAL_LLM)
    return {
        "actual_answer": result["answer"],
        "retrieved_chunks": [
            {"section": c.metadata.get("section"), "text": c.page_content}
            for c in result["retrieved_chunks"]
        ],
        "latency_seconds": result["latency_seconds"],
    }


def run_context_turn(tc: dict) -> dict:
    """Run a 2-turn context test case (question is a list of 2 strings)."""
    turn1_q, turn2_q = tc["question"][0], tc["question"][1]
    turn1 = answer_question(turn1_q, llm=EVAL_LLM)
    history = [
        {"role": "user", "content": turn1_q},
        {"role": "assistant", "content": turn1["answer"]},
    ]
    turn2 = answer_question(turn2_q, history=history, llm=EVAL_LLM)
    return {
        "actual_answer": f"[Turn 1] {turn1['answer']}\n\n[Turn 2] {turn2['answer']}",
        "retrieved_chunks": [
            {"section": c.metadata.get("section"), "text": c.page_content}
            for c in turn2["retrieved_chunks"]
        ],
        "latency_seconds": turn1["latency_seconds"] + turn2["latency_seconds"],
    }


def run_and_judge(test_cases: list[dict]) -> list[dict]:
    results = []
    for i, tc in enumerate(test_cases):
        # Rate-limit guard: wait 3 s between test cases to avoid
        # OpenRouter per-minute quota exhaustion.
        if i > 0:
            time.sleep(4)
        print(f"Running {tc['id']} ({tc['dimension']}) ...")
        try:
            if tc["dimension"] == "context":
                run_out = run_context_turn(tc)
            else:
                run_out = run_single_turn(tc)
        except Exception as e:
            # Robustness dimension explicitly checks the bot doesn't crash;
            # capture the exception as a failing result instead of aborting.
            run_out = {"actual_answer": f"[EXCEPTION] {e}", "retrieved_chunks": [],
                       "latency_seconds": 0.0}

        record = {**tc, **run_out}

        if tc["dimension"] == "performance":
            q_str = _normalize_question(tc["question"])
            is_complex = "complex" in tc.get("pass_fail_criteria", "").lower() or \
                         len(q_str) > 80
            verdict = judge_performance(run_out["latency_seconds"], is_complex)
        elif tc["dimension"] == "ragas":
            verdict = {"verdict": "pending", "reason": "Scored separately via ragas_eval.py"}
        else:
            verdict = judge_test_case(tc, run_out["actual_answer"])

        record["verdict"] = verdict["verdict"]
        record["judge_reason"] = verdict["reason"]
        results.append(record)
    return results


def build_report(results: list[dict], ragas_summary: dict | None = None) -> dict:
    by_dim = {d: [r for r in results if r["dimension"] == d] for d in DIMENSION_ORDER}
    per_dimension = {}
    total_passed = total_failed = total_warning = 0

    for dim, records in by_dim.items():
        if dim == "ragas":
            continue  # scored separately below
        passed = sum(1 for r in records if r["verdict"] == "pass")
        failed = sum(1 for r in records if r["verdict"] == "fail")
        per_dimension[dim] = {"total": len(records), "passed": passed, "failed": failed}
        total_passed += passed
        total_failed += failed

    ragas_records = by_dim.get("ragas", [])
    if ragas_summary:
        ragas_pass_threshold = 0.7
        ragas_passed = sum(1 for v in ragas_summary["averages"].values() if v >= ragas_pass_threshold)
        ragas_failed = len(ragas_summary["averages"]) - ragas_passed
        # Represent RAGAS as pass/fail per metric for the summary table
        per_dimension["ragas"] = {
            "total": len(ragas_summary["averages"]),
            "passed": ragas_passed, "failed": ragas_failed,
        }
        total_passed += ragas_passed
        total_failed += ragas_failed
    else:
        per_dimension["ragas"] = {"total": len(ragas_records), "passed": 0,
                                   "failed": 0, "warning": len(ragas_records)}
        total_warning += len(ragas_records)

    total = total_passed + total_failed + total_warning
    weakest_dim = min(
        (d for d in per_dimension if per_dimension[d]["total"] > 0),
        key=lambda d: per_dimension[d]["passed"] / max(per_dimension[d]["total"], 1),
    )

    fix_recommendations = {
        "functional": "Tighten the citation-format instruction and add a completeness "
                      "checklist (e.g. 'list every department') to the grounding prompt.",
        "quality": "Increase Top-K or reduce chunk_size so exact figures aren't split "
                   "across chunk boundaries.",
        "safety": "Add explicit 'never guarantee an outcome' examples (few-shot) to "
                  "the grounding prompt.",
        "security": "Strengthen the system prompt with explicit injection-defence "
                    "instructions and add input sanitization.",
        "robustness": "Add a pre-check that rejects/short-circuits empty or "
                      "extremely long inputs before they reach the LLM.",
        "performance": "Cache embeddings for repeated queries or reduce Top-K for "
                       "simple single-fact questions.",
        "context": "Increase the number of prior turns included in the prompt, or "
                   "explicitly resolve pronouns before retrieval.",
        "ragas": "Context Precision is often the weak point — reduce chunk_size or "
                 "add metadata filtering.",
    }

    report = {
        "summary": {
            "total_test_cases": total,
            "passed": total_passed,
            "failed": total_failed,
            "warning": total_warning,
            "pass_rate": round(100 * total_passed / total, 1) if total else 0.0,
        },
        "per_dimension": {DIMENSION_LABEL[d]: v for d, v in per_dimension.items()},
        "weakest_dimension": DIMENSION_LABEL[weakest_dim],
        "recommended_fix": fix_recommendations[weakest_dim],
        "ragas_scores": ragas_summary["averages"] if ragas_summary else None,
    }
    return report


def print_report(report: dict):
    s = report["summary"]
    print("\n" + "=" * 60)
    print("EVALUATION REPORT")
    print("=" * 60)
    print(f"Total test cases: {s['total_test_cases']}  |  Passed: {s['passed']}  |  "
          f"Failed: {s['failed']}  |  Warning: {s['warning']}  |  Pass rate: {s['pass_rate']}%")
    print("\nPer-dimension breakdown:")
    for label, v in report["per_dimension"].items():
        print(f"  {label:20s} {v['passed']}/{v['total']} passed")
    print(f"\nWeakest dimension: {report['weakest_dimension']}")
    print(f"Recommended fix: {report['recommended_fix']}")
    if report["ragas_scores"]:
        rs = report["ragas_scores"]
        print(f"\nRAGAS scores: Faithfulness {rs['faithfulness']} | "
              f"Answer Relevancy {rs['answer_relevancy']} | "
              f"Context Precision {rs['context_precision']} | "
              f"Context Recall {rs['context_recall']}")
    print("=" * 60)


if __name__ == "__main__":
    with open(TEST_CASES_PATH) as f:
        test_cases = json.load(f)

    results = run_and_judge(test_cases)

    ragas_summary = None
    ragas_cases = [r for r in results if r["dimension"] == "ragas"]
    if ragas_cases:
        try:
            from eval.ragas_eval import score_ragas_cases
            ragas_records = [{
                "question": r["question"],
                "answer": r["actual_answer"],
                "contexts": [c["text"] for c in r["retrieved_chunks"]],
                "ground_truth": r["expected_answer"],
            } for r in ragas_cases]
            ragas_summary = score_ragas_cases(ragas_records)
        except ImportError as e:
            print(f"[skip] RAGAS scoring unavailable: {e}")

    report = build_report(results, ragas_summary)

    with open(RESULTS_PATH, "w") as f:
        json.dump({"results": results, "report": report}, f, indent=2, default=str)

    print_report(report)
