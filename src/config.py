"""
Central configuration for the BVRITH College FAQ Chatbot.

All the "knobs" the lab brief asks you to justify live here in one place,
so retrieval, ingestion, and the UI all agree on the same settings.
"""
import os

try:
    from dotenv import load_dotenv
    load_dotenv()  # loads a .env file in the project root, if present
except ImportError:
    pass  # python-dotenv not installed -- fall back to real environment variables

# ---------------------------------------------------------------------------
# API keys / providers
# ---------------------------------------------------------------------------
# The CHATBOT ITSELF (the thing under test) runs on GPT-4o mini served
# through GitHub Models -- this uses your GitHub account's free/included
# model access (a Personal Access Token with "models: read" scope), not a
# separate paid OpenAI key.
#   export GITHUB_TOKEN="ghp_..."
# GitHub Models exposes an OpenAI-compatible /chat/completions endpoint.
# The inference host has changed name over time (models.inference.ai.azure.com
# -> models.github.ai/inference); override GITHUB_MODELS_BASE_URL if GitHub
# has moved it again by the time you run this -- check
# https://docs.github.com/en/github-models for the current endpoint.
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
GITHUB_MODELS_BASE_URL = os.environ.get(
    "GITHUB_MODELS_BASE_URL", "https://models.github.ai/inference"
)

# Everything that should NOT be the same model as the chatbot under test
# (embeddings, the test-case generator, and the judge) goes through
# OpenRouter instead, so the "three-LLM pattern" from Day 4 stays honest --
# the judge is never grading its own homework.
#   export OPENROUTER_API_KEY="sk-or-..."
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# Optional: a separate key for the LLM-as-judge model. Falls back to
# OPENROUTER_API_KEY if unset.
JUDGE_API_KEY = os.environ.get("JUDGE_API_KEY", OPENROUTER_API_KEY)

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
# The chatbot under test -- served via GitHub Models, paid for by your GitHub
# token's included model usage rather than a separate OpenAI billing account.
GENERATION_MODEL = "gpt-4o-mini"
GENERATION_PROVIDER = "github"          # "github" or "openrouter" -- see get_chat_llm()

EMBEDDING_MODEL = "openai/text-embedding-3-small"   # 1536-dim, via OpenRouter
TEST_GENERATOR_MODEL = "openai/gpt-4o-mini"         # LLM #1: writes test cases, via OpenRouter
JUDGE_MODEL = "openai/gpt-4o-mini"                  # LLM #3: different from generator, via OpenRouter

# ---------------------------------------------------------------------------
# Document / chunking
# ---------------------------------------------------------------------------
SOURCE_DOC_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "BVRITH_Knowledge_Base.docx")
SOURCE_DOC_NAME = "BVRITH_Knowledge_Base.docx"

# Chunking strategy: the source document uses explicit Heading-1 / Heading-2
# sections (About, Departments, Admissions, Fees, Placements, Campus,
# Faculty, Contact). We split on paragraph boundaries first (so headings and
# their content stay together) with RecursiveCharacterTextSplitter as the
# fallback splitter within an oversized section.
#
# CHUNK_SIZE = 800 chars (~150-200 tokens): small enough that a retrieved
# chunk maps to roughly one sub-topic (e.g. one fee-batch table, one
# accreditation list) rather than an entire section, which keeps retrieval
# precision high. Because several of our "facts" are short tables/lists
# rather than long prose, an oversized chunk size would pull in unrelated
# neighboring facts and dilute the LLM's context.
# CHUNK_OVERLAP = 120 chars (~15%): enough to preserve a heading or a
# trailing sentence that would otherwise be orphaned at a chunk boundary,
# without duplicating so much content that retrieval returns near-identical
# chunks for the same query.
CHUNK_SIZE = 800
CHUNK_OVERLAP = 120

# ---------------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------------
# TOP_K = 5: the lab's suggested starting point. Our document is short
# (~2-3k words) and organized into 8 clearly separated sections, so 5 chunks
# is normally enough to cover one section plus a neighbor for cross-section
# questions (e.g. "which branch has the highest fee AND best placements")
# without diluting the prompt with irrelevant sections.
TOP_K = 5

SECTIONS = [
    "About BVRITH",
    "Departments",
    "Admissions",
    "Fee Structure",
    "Placements",
    "Campus & Facilities",
    "Faculty",
    "Contact",
]

# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------
CHROMA_DIR = os.path.join(os.path.dirname(__file__), "..", "chroma_db")
COLLECTION_NAME = "bvrith_faq"

PROFILE_STORE_PATH = os.path.join(os.path.dirname(__file__), "..", "data_store", "user_profiles.json")
PROFILE_AUTO_EXPIRE_DAYS = 30

LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "logs")
LLM_CALL_LOG_PATH = os.path.join(LOG_DIR, "llm_calls.jsonl")

# ---------------------------------------------------------------------------
# Performance SLA (Dimension 06 of the eval suite; also Day 5 S3 alerting)
# ---------------------------------------------------------------------------
SIMPLE_QUERY_SLA_SECONDS = 6
COMPLEX_QUERY_SLA_SECONDS = 12

# ---------------------------------------------------------------------------
# Day 5, Session 3 -- observability thresholds
# ---------------------------------------------------------------------------
ALERT_LATENCY_SECONDS = 10
ALERT_COST_PER_QUERY_USD = 0.10
ALERT_ERROR_RATE_WINDOW = 20     # rolling window size
ALERT_ERROR_RATE_THRESHOLD = 0.05
MAX_INPUT_CHARS = 2000

# Rough per-1K-token USD pricing used only to *estimate* logged cost.
# GPT-4o mini list pricing (approximate, update if OpenAI/GitHub changes it).
PRICE_PER_1K_INPUT_TOKENS_USD = 0.00015
PRICE_PER_1K_OUTPUT_TOKENS_USD = 0.0006

# ---------------------------------------------------------------------------
# Day 5, Session 2 -- memory
# ---------------------------------------------------------------------------
SHORT_TERM_TURNS_VERBATIM = 10   # keep this many most-recent turns verbatim
SUMMARIZE_EVERY_N_TURNS = 10     # trigger a re-summarization every N turns

