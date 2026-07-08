"""
Day 5, Session 3 -- Exercise 1: wrap every LLM call with logging.

logged_llm_call() wraps a LangChain chat model .invoke() call and logs the
7 required fields: timestamp, model, input_tokens, output_tokens, latency,
estimated_cost_usd, status. Every LLM call site in the project (RAG
generation, tool-calling turns, memory summarization, the judge) should call
through this wrapper instead of invoking the model directly.

Logs are kept in-memory for the current session (SESSION_LOG) AND appended to
a .jsonl file for persistence across restarts.
"""
from __future__ import annotations
import datetime as dt
import json
import os
import sys
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import config

SESSION_LOG: list[dict] = []


def _extract_token_usage(response) -> tuple[int, int]:
    """LangChain surfaces provider token usage in different places depending
    on the integration version; check the common spots defensively."""
    usage = getattr(response, "usage_metadata", None)
    if usage:
        return usage.get("input_tokens", 0), usage.get("output_tokens", 0)

    meta = getattr(response, "response_metadata", {}) or {}
    token_usage = meta.get("token_usage") or meta.get("usage") or {}
    input_tokens = token_usage.get("prompt_tokens", token_usage.get("input_tokens", 0))
    output_tokens = token_usage.get("completion_tokens", token_usage.get("output_tokens", 0))
    return input_tokens, output_tokens


def _estimate_cost(input_tokens: int, output_tokens: int) -> float:
    cost = (input_tokens / 1000) * config.PRICE_PER_1K_INPUT_TOKENS_USD
    cost += (output_tokens / 1000) * config.PRICE_PER_1K_OUTPUT_TOKENS_USD
    return round(cost, 6)


def logged_llm_call(llm, messages, call_type: str = "generation", model_name: str | None = None) -> dict:
    """
    Invokes `llm.invoke(messages)`, logs the call, and returns:
        {"response": <the LangChain response>, "log_entry": {...}}

    call_type: a free-form label -- "rag_generation", "tool_call",
    "summarization", "judge", "test_generation" -- so logs can be filtered
    per exercise/pipeline stage.
    """
    start = time.time()
    status = "success"
    error_message = None
    response = None
    try:
        response = llm.invoke(messages)
    except Exception as e:
        status = "failure"
        error_message = str(e)
    latency = round(time.time() - start, 4)

    input_tokens, output_tokens = _extract_token_usage(response) if response is not None else (0, 0)
    cost = _estimate_cost(input_tokens, output_tokens)

    log_entry = {
        "timestamp": dt.datetime.now().isoformat(),
        "call_type": call_type,
        "model": model_name or getattr(llm, "model_name", getattr(llm, "model", "unknown")),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_seconds": latency,
        "estimated_cost_usd": cost,
        "status": status,
        "error": error_message,
    }
    SESSION_LOG.append(log_entry)
    _append_to_jsonl(log_entry)

    if status == "failure":
        raise RuntimeError(f"LLM call failed: {error_message}")

    return {"response": response, "log_entry": log_entry}


def _append_to_jsonl(entry: dict):
    os.makedirs(config.LOG_DIR, exist_ok=True)
    with open(config.LLM_CALL_LOG_PATH, "a") as f:
        f.write(json.dumps(entry) + "\n")


def read_jsonl_log(path: str | None = None) -> list[dict]:
    path = path or config.LLM_CALL_LOG_PATH
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def session_summary(log: list[dict] | None = None) -> dict:
    """Aggregate stats for the Exercise 2 sidebar dashboard."""
    log = log if log is not None else SESSION_LOG
    if not log:
        return {"total_queries": 0, "avg_latency": 0.0, "p95_latency": 0.0,
                "total_cost_usd": 0.0, "total_tokens": 0, "error_count": 0}

    latencies = sorted(e["latency_seconds"] for e in log)
    p95_index = max(0, int(len(latencies) * 0.95) - 1)
    total_tokens = sum(e["input_tokens"] + e["output_tokens"] for e in log)
    return {
        "total_queries": len(log),
        "avg_latency": round(sum(latencies) / len(latencies), 3),
        "p95_latency": round(latencies[p95_index], 3),
        "total_cost_usd": round(sum(e["estimated_cost_usd"] for e in log), 4),
        "total_tokens": total_tokens,
        "error_count": sum(1 for e in log if e["status"] == "failure"),
    }
