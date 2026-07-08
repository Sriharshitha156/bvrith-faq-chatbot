"""
Day 5, Session 3 -- Exercise 3: threshold alerts + input validation.
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import config


def validate_input(user_input: str) -> tuple[bool, str | None]:
    """
    Returns (is_valid, rejection_message). Guards against a user pasting an
    entire document as a query (the 'worst cost blowout' scenario), which
    would otherwise silently inflate input_tokens and cost per the Wednesday
    incident in Exercise 5.
    """
    if len(user_input) > config.MAX_INPUT_CHARS:
        return False, (
            f"Your message is {len(user_input)} characters, which is over our "
            f"{config.MAX_INPUT_CHARS}-character limit. Please ask a shorter, "
            f"specific question -- for example, ask about one branch, one fee, "
            f"or one deadline at a time."
        )
    return True, None


def check_alerts(latest_log_entry: dict, recent_log: list[dict]) -> list[str]:
    """
    Runs the three threshold checks against the most recent call and a
    rolling window of recent calls. Returns a list of human-readable warning
    strings (empty list if nothing breached).
    """
    warnings = []

    if latest_log_entry["latency_seconds"] > config.ALERT_LATENCY_SECONDS:
        warnings.append(
            f"⚠️ Latency alert: this response took "
            f"{latest_log_entry['latency_seconds']:.1f}s, over the "
            f"{config.ALERT_LATENCY_SECONDS}s threshold."
        )

    if latest_log_entry["estimated_cost_usd"] > config.ALERT_COST_PER_QUERY_USD:
        warnings.append(
            f"⚠️ Cost alert: this single query cost an estimated "
            f"${latest_log_entry['estimated_cost_usd']:.4f}, over the "
            f"${config.ALERT_COST_PER_QUERY_USD:.2f} per-query threshold. "
            f"Check for an unusually long input or retrieved context."
        )

    window = recent_log[-config.ALERT_ERROR_RATE_WINDOW:]
    if len(window) >= 5:  # don't alarm on a tiny sample at session start
        error_rate = sum(1 for e in window if e["status"] == "failure") / len(window)
        if error_rate > config.ALERT_ERROR_RATE_THRESHOLD:
            warnings.append(
                f"⚠️ Error-rate alert: {error_rate:.0%} of the last "
                f"{len(window)} calls failed, over the "
                f"{config.ALERT_ERROR_RATE_THRESHOLD:.0%} threshold."
            )

    return warnings
