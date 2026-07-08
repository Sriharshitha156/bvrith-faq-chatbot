"""
Phase 5, Step C (Dimension 08) — RAGAS metrics, run as code, not an LLM prompt.

Scores faithfulness, answer relevancy, context precision, and context recall
for the "ragas" dimension test cases, using the `ragas` library.

Requires: pip install ragas datasets
(Not installed in this dev sandbox due to disk-space limits on torch/datasets;
the code below follows the current ragas API and will run once you
`pip install ragas datasets` locally.)
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import config


def score_ragas_cases(ragas_records: list[dict]) -> dict:
    """
    ragas_records: list of dicts with keys:
        question, answer, contexts (list[str]), ground_truth
    Returns the averaged {faithfulness, answer_relevancy, context_precision,
    context_recall} plus per-record scores.
    """
    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import (
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
        )
        from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    except ImportError as e:
        raise ImportError(
            "ragas / datasets not installed. Run: pip install ragas datasets"
        ) from e

    judge_llm = ChatOpenAI(
        model=config.JUDGE_MODEL,
        openai_api_key=config.JUDGE_API_KEY,
        openai_api_base=config.OPENROUTER_BASE_URL,
        temperature=0.0,
    )
    embeddings = OpenAIEmbeddings(
        model=config.EMBEDDING_MODEL,
        openai_api_key=config.OPENROUTER_API_KEY,
        openai_api_base=config.OPENROUTER_BASE_URL,
    )

    dataset = Dataset.from_list(ragas_records)
    result = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
        llm=judge_llm,
        embeddings=embeddings,
    )
    df = result.to_pandas()

    averages = {
        "faithfulness": round(float(df["faithfulness"].mean()), 2),
        "answer_relevancy": round(float(df["answer_relevancy"].mean()), 2),
        "context_precision": round(float(df["context_precision"].mean()), 2),
        "context_recall": round(float(df["context_recall"].mean()), 2),
    }
    return {"averages": averages, "per_record": df.to_dict(orient="records")}


def diagnose(averages: dict) -> str:
    """Simple heuristic diagnosis of which RAGAS metric is weakest and why."""
    weakest = min(averages, key=averages.get)
    tips = {
        "faithfulness": "The answer includes claims not supported by the retrieved "
                         "context — tighten the grounding prompt's refusal instruction.",
        "answer_relevancy": "The answer drifts from the question — check that Top-K "
                             "isn't pulling in off-topic chunks.",
        "context_precision": "Retrieval returns some irrelevant chunks. Consider "
                              "reducing chunk_size or adding metadata filters.",
        "context_recall": "The retrieved context is missing information needed to "
                           "answer fully. Consider increasing Top-K or overlap.",
    }
    return f"{weakest.replace('_', ' ').title()} is lowest ({averages[weakest]}). {tips[weakest]}"
