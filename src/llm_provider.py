"""
Centralized LLM/embedding client construction.

The chatbot under test (GENERATION_MODEL, gpt-4o-mini) is served through
GitHub Models using your GITHUB_TOKEN -- this is billed against your GitHub
account's included model usage, not a separate paid OpenAI key.

Everything else (embeddings, the test-case generator, the judge) goes
through OpenRouter with OPENROUTER_API_KEY, so the model actually being
evaluated is never the same model doing the embedding or the judging.
"""
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from src import config


def get_chat_llm(temperature: float = 0.0) -> ChatOpenAI:
    """The chatbot under test: GPT-4o mini via GitHub Models."""
    if not config.GITHUB_TOKEN:
        raise RuntimeError(
            "GITHUB_TOKEN is not set. Create a GitHub Personal Access Token "
            "with model access (see https://docs.github.com/en/github-models) "
            "and export it:\n  export GITHUB_TOKEN='ghp_...'"
        )
    return ChatOpenAI(
        model=config.GENERATION_MODEL,
        openai_api_key=config.GITHUB_TOKEN,
        openai_api_base=config.GITHUB_MODELS_BASE_URL,
        temperature=temperature,
    )


def get_openrouter_llm(model: str, temperature: float = 0.0, api_key: str | None = None, **kwargs) -> ChatOpenAI:
    """Any non-chatbot model (test generator, judge) via OpenRouter."""
    key = api_key or config.OPENROUTER_API_KEY
    if not key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. Export it before running this "
            "component:\n  export OPENROUTER_API_KEY='sk-or-...'"
        )
    return ChatOpenAI(
        model=model,
        openai_api_key=key,
        openai_api_base=config.OPENROUTER_BASE_URL,
        temperature=temperature,
        **kwargs,
    )


def get_embeddings() -> OpenAIEmbeddings:
    """Embeddings always via OpenRouter (text-embedding-3-small)."""
    if not config.OPENROUTER_API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. Export it before running "
            "ingestion or retrieval:\n  export OPENROUTER_API_KEY='sk-or-...'"
        )
    return OpenAIEmbeddings(
        model=config.EMBEDDING_MODEL,
        openai_api_key=config.OPENROUTER_API_KEY,
        openai_api_base=config.OPENROUTER_BASE_URL,
    )
