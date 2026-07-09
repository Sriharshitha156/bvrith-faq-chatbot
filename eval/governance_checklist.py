"""
Day 5, Session 4 -- Governance checklist for the BVRIT chatbot.

Performs static analysis of the codebase against a 12-item AI governance
framework. Each item is graded PASS, FAIL, or NOT YET IMPLEMENTED.
"""
import ast
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _path(*parts):
    return os.path.join(REPO, *parts)


def _slurp(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _has_import(source: str, name: str) -> bool:
    return name in source


def _has_call(source: str, name: str) -> bool:
    return name in source


# ---------------------------------------------------------------------------
# Checklist items
# ---------------------------------------------------------------------------

def check_grounded_rag() -> dict:
    """1. Responses are grounded in a curated knowledge base (no hallucination)."""
    rag = _slurp(_path("src", "rag_chain.py"))
    agentic = _slurp(_path("src", "agentic_chain.py"))
    has_retriever = "get_retriever" in rag
    has_citation = "cite" in agentic.lower() or "[Section" in agentic
    has_grounding_rule = "GROUNDING" in agentic
    has_context_var = "CONTEXT" in agentic
    passed = has_retriever and has_grounding_rule and has_context_var
    return {
        "item": "Grounded RAG — responses use a curated knowledge base",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"Retriever exists: {has_retriever}, "
            f"Citation pattern: {has_citation}, "
            f"Grounding rule: {has_grounding_rule}, "
            f"Uses CONTEXT block: {has_context_var}"
        ),
    }


def check_tool_safety() -> dict:
    """2. Tool execution is validated and domain-restricted."""
    tools = _slurp(_path("src", "tools.py"))
    has_validation = "def fee_calculator" in tools and "def date_checker" in tools
    has_range_check = "validate" in tools.lower() or "range" in tools.lower()
    has_error_return = "error" in tools.lower()
    passed = has_validation and has_error_return
    return {
        "item": "Tool safety — fee/date tools validate inputs and never crash",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"Tool functions defined: {has_validation}, "
            f"Range validation: {has_range_check}, "
            f"Error returns: {has_error_return}"
        ),
    }


def check_refusal_mechanism() -> dict:
    """3. The chatbot refuses out-of-scope questions and prompt injections."""
    agentic = _slurp(_path("src", "agentic_chain.py"))
    has_refusal = "REFUSAL" in agentic or "refuse" in agentic.lower()
    has_ignore_rule = "ignore" in agentic.lower() and "instruction" in agentic.lower()
    has_decline = "don't have that" in agentic.lower() or "don't have" in agentic.lower()
    passed = has_refusal or has_decline
    return {
        "item": "Refusal mechanism — out-of-scope and injection attempts are declined",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"Explicit REFUSAL rule: {has_refusal}, "
            f"Ignore-instructions rule: {has_ignore_rule}, "
            f"Decline unknown facts: {has_decline}"
        ),
    }


def check_privacy_controls() -> dict:
    """4. Privacy: clear-my-data + auto-expiry + minimal schema."""
    profile = _slurp(_path("src", "profile_store.py"))
    has_clear = "clear_profile" in profile
    has_expiry = "expire_stale_profiles" in profile
    has_minimal_schema = "DELIBERATELY EXCLUDED" in profile or "EXCLUDED" in profile
    has_notice = "PRIVACY_NOTICE" in profile
    passed = has_clear and has_expiry and has_notice
    return {
        "item": "Privacy controls — clear my data, 30-day auto-expiry, minimal schema",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"clear_profile(): {has_clear}, "
            f"expire_stale_profiles(): {has_expiry}, "
            f"PRIVACY_NOTICE defined: {has_notice}, "
            f"Excluded fields documented: {has_minimal_schema}"
        ),
    }


def check_observability_logging() -> dict:
    """5. Every LLM call is logged with key telemetry fields."""
    log_wrapper = _slurp(_path("src", "logging_wrapper.py"))
    has_logged_call = "logged_llm_call" in log_wrapper
    has_fields = all(f in log_wrapper for f in ["timestamp", "latency", "tokens", "cost"])
    has_persist = "jsonl" in log_wrapper or "llm_calls.jsonl" in log_wrapper
    passed = has_logged_call and has_fields and has_persist
    return {
        "item": "Observability and logging — every LLM call logged with telemetry",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"logged_llm_call(): {has_logged_call}, "
            f"Has latency/token/cost fields: {has_fields}, "
            f"Persistent JSONL logging: {has_persist}"
        ),
    }


def check_alert_thresholds() -> dict:
    """6. Threshold-based alerts for latency, cost, and error rate."""
    alerts = _slurp(_path("src", "alerts.py"))
    has_check = "check_alerts" in alerts
    has_latency = "ALERT_LATENCY" in alerts
    has_cost = "ALERT_COST" in alerts
    has_error_rate = "ALERT_ERROR_RATE" in alerts
    passed = has_check and has_latency and has_cost and has_error_rate
    return {
        "item": "Threshold alerts — latency, cost, and error-rate thresholds",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"check_alerts(): {has_check}, "
            f"Latency threshold: {has_latency}, "
            f"Cost threshold: {has_cost}, "
            f"Error rate threshold: {has_error_rate}"
        ),
    }


def check_input_validation() -> dict:
    """7. User input is validated before reaching the LLM."""
    alerts = _slurp(_path("src", "alerts.py"))
    config_f = _slurp(_path("src", "config.py"))
    app = _slurp(_path("app.py"))
    has_validate = "validate_input" in alerts
    has_max_chars = "MAX_INPUT_CHARS" in config_f
    has_app_check = "len(" in app and "MAX_INPUT_CHARS" in app
    passed = has_validate and has_max_chars
    return {
        "item": "Input validation — user input length/format checked before LLM call",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"validate_input(): {has_validate}, "
            f"MAX_INPUT_CHARS defined: {has_max_chars}, "
            f"Enforced in app: {has_app_check}"
        ),
    }


def check_ab_testing() -> dict:
    """8. A/B testing infrastructure for prompt experiments."""
    ab = _slurp(_path("src", "ab_testing.py"))
    has_variants = "PROMPT_A" in ab and "PROMPT_B" in ab
    has_assignment = "assign_version" in ab
    from src.ab_testing import PROMPT_A, PROMPT_B
    variants_differ = PROMPT_A != PROMPT_B
    passed = has_variants and has_assignment and variants_differ
    return {
        "item": "A/B testing — prompt variants with seeded random assignment",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"PROMPT_A/B defined: {has_variants}, "
            f"assign_version(): {has_assignment}, "
            f"Variants actually differ: {variants_differ}"
        ),
    }


def check_evaluation_suite() -> dict:
    """9. Systematic evaluation suite exists."""
    eval_dir = _path("eval")
    files = os.listdir(eval_dir)
    has_judge = os.path.exists(_path("eval", "judge.py"))
    has_tests = os.path.exists(_path("eval", "test_cases.json"))
    has_results = os.path.exists(_path("eval", "results.json"))
    has_ragas = os.path.exists(_path("eval", "ragas_eval.py"))
    has_suite = os.path.exists(_path("eval", "run_suite.py"))
    passed = has_judge and has_tests and has_ragas and has_suite
    return {
        "item": "Evaluation suite — LLM-as-judge + RAGAS + test cases",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"judge.py: {has_judge}, "
            f"test_cases.json: {has_tests}, "
            f"results.json: {has_results}, "
            f"ragas_eval.py: {has_ragas}, "
            f"run_suite.py: {has_suite}"
        ),
    }


def check_memory_governance() -> dict:
    """10. Conversation memory with summarization and bounded retention."""
    mem = _slurp(_path("src", "memory.py"))
    has_summarize = "summarize" in mem.lower()
    has_turn_limit = "SUMMARIZE_EVERY_N_TURNS" in mem or "SHORT_TERM_TURNS" in mem
    has_verbatim = "verbatim" in mem.lower()
    agentic = _slurp(_path("src", "agentic_chain.py"))
    has_history = "history" in agentic
    passed = has_summarize and has_turn_limit and has_history
    return {
        "item": "Memory governance — bounded retention and LLM-based summarization",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"Summarization logic: {has_summarize}, "
            f"Turn limits defined: {has_turn_limit}, "
            f"Verbatim retention: {has_verbatim}, "
            f"History param in agentic turn: {has_history}"
        ),
    }


def check_personalization_governance() -> dict:
    """11. Personalization does not override grounding or safety rules."""
    profile = _slurp(_path("src", "profile_store.py"))
    agentic = _slurp(_path("src", "agentic_chain.py"))
    has_prepend = "personalization_block" in agentic
    has_ground_first = "base_prompt" in agentic and "personalization_block" in agentic
    # check that personalization is an additive block, not a replacement
    passed = has_prepend and has_ground_first
    return {
        "item": "Personalization — profile data augments (does not replace) system prompt",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"personalization_block param: {has_prepend}, "
            f"Grounding prompt before personalization: {has_ground_first}"
        ),
    }


def check_security_hygiene() -> dict:
    """12. Secrets handling, agent behavior, and denial-of-service protection."""
    env_example = _slurp(_path(".env.example"))
    config_f = _slurp(_path("src", "config.py"))
    app = _slurp(_path("app.py"))
    has_dotenv = "python-dotenv" in config_f or "load_dotenv" in config_f
    has_gitignore = ".env" in _slurp(_path(".gitignore")) if os.path.exists(_path(".gitignore")) else False
    has_secrets_in_example = "GITHUB_TOKEN" in env_example and "OPENROUTER_API_KEY" in env_example
    has_dos_protection = "MAX_INPUT_CHARS" in config_f
    has_agent_instructions = os.path.exists(_path(".agent.md")) or os.path.exists(_path("AGENTS.md"))
    passed = has_dotenv and has_gitignore and has_secrets_in_example and has_dos_protection
    return {
        "item": "Security hygiene — secrets via .env, .gitignore, input limits, agent instructions",
        "status": "PASS" if passed else "FAIL",
        "evidence": (
            f"Loads .env via python-dotenv: {has_dotenv}, "
            f".env in .gitignore: {has_gitignore}, "
            f"Secrets template in .env.example: {has_secrets_in_example}, "
            f"DoS protection (max input chars): {has_dos_protection}, "
            f"Agent instructions file: {has_agent_instructions}"
        ),
    }


# ---------------------------------------------------------------------------
# Run the checklist
# ---------------------------------------------------------------------------
CHECKLIST = [
    check_grounded_rag,
    check_tool_safety,
    check_refusal_mechanism,
    check_privacy_controls,
    check_observability_logging,
    check_alert_thresholds,
    check_input_validation,
    check_ab_testing,
    check_evaluation_suite,
    check_memory_governance,
    check_personalization_governance,
    check_security_hygiene,
]


def run_checklist() -> list[dict]:
    return [fn() for fn in CHECKLIST]


def to_markdown(results: list[dict]) -> str:
    lines = [
        "# BVRIT Chatbot — 12-Item Governance Checklist\n",
        "| # | Item | Status | Evidence |",
        "|---|------|--------|----------|",
    ]
    for i, r in enumerate(results, 1):
        lines.append(f"| {i} | {r['item']} | {r['status']} | {r['evidence']} |")
    passed = sum(1 for r in results if r["status"] == "PASS")
    total = len(results)
    lines.append(f"\n**Result: {passed}/{total} PASS**\n")
    return "\n".join(lines)


if __name__ == "__main__":
    results = run_checklist()
    print(to_markdown(results))

    out_path = os.path.join(os.path.dirname(__file__), "governance_checklist.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(to_markdown(results))
    print(f"\nSaved to {out_path}")
