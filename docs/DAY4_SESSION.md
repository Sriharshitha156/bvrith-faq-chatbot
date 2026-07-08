# BVRITH College FAQ Chatbot — RAG + RAGAS Evaluation

A RAG-powered chatbot grounded in the official BVRIT HYDERABAD College of
Engineering for Women website (bvrithyderabad.edu.in), built for the Day 4
afternoon lab.

## Project layout

```
bvrith_faq_bot/
├── data/
│   └── BVRITH_Knowledge_Base.docx   # curated, section-headed source document
├── chroma_db/                       # persisted vector store (created on first run)
├── src/
│   ├── config.py                    # all knobs: chunk size, top-k, models
│   ├── ingest.py                    # Phase 1: load -> chunk -> embed -> persist
│   └── rag_chain.py                 # Phase 2+3: retrieval + grounded generation
├── eval/
│   ├── generate_tests.py            # Step A: LLM generates 20 test cases (8 dims)
│   ├── judge.py                     # Step C: LLM-as-judge (functional..context)
│   ├── ragas_eval.py                # Step C: RAGAS metrics (dimension 08)
│   └── run_suite.py                 # Steps B+D: run suite, judge, build report
├── app.py                           # Phase 4: Streamlit chat UI
└── requirements.txt
```

## Setup

> **Note:** this doc reflects the original Day 4 build. As of Day 5, the
> chatbot's generation model runs on GPT-4o mini via **GitHub Models**
> (`GITHUB_TOKEN`) instead of OpenRouter — see the root `README.md` for the
> current provider split. Embeddings, the test generator, and the judge
> still use OpenRouter as described below.

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Chatbot generation (GPT-4o mini via GitHub Models):
export GITHUB_TOKEN="ghp_..."

# Embeddings + test generator + judge, via OpenRouter:
export OPENROUTER_API_KEY="sk-or-..."

# Optional: use a different model/key for the judge, to avoid self-bias
# (defaults to OPENROUTER_API_KEY / a different model string if unset):
export JUDGE_API_KEY="sk-or-..."
```

All model names, chunk size, overlap, and top-k live in `src/config.py` —
change them there rather than passing flags around.

## Phase 1 — Ingest and index

```bash
python -m src.ingest
```

This loads `data/BVRITH_Knowledge_Base.docx`, splits it into 8 top-level
sections (About, Departments, Admissions, Fee Structure, Placements, Campus &
Facilities, Faculty, Contact), sub-chunks any oversized section with
`RecursiveCharacterTextSplitter` (chunk_size=800, overlap=120 — see the
comment in `config.py` for the reasoning), embeds with
`text-embedding-3-small`, and persists to a local Chroma store at
`chroma_db/`. Run it twice — the second run loads the persisted index and
prints the reloaded chunk count so you can confirm persistence.

## Phase 2 — Retrieval smoke test

```bash
python -m src.rag_chain
```

Runs 3 known queries and prints the retrieved chunks (section + chunk_id +
preview) before any generation happens, per the lab's "verify retrieval in
isolation" guidance.

## Phase 3 & 4 — Chat UI

```bash
streamlit run app.py
```

Sidebar shows knowledge-base status (doc name, chunk count, index health),
retrieval settings (top-k slider, section filter dropdown), and model names.
The chat area shows every answer with a "📎 Sources" expander (section +
chunk id) and an orange "REFUSED" badge whenever the bot declines to answer
because the fact isn't in the knowledge base.

## Phase 5 — Evaluation suite

```bash
# Step A: generate ~20 test cases across all 8 dimensions
python -m eval.generate_tests

# Steps B+C+D: run them against the live chatbot, judge, and report
python -m eval.run_suite
```

`run_suite.py` prints a structured report (total/pass/fail/warning, per-
dimension breakdown, weakest dimension + fix, and RAGAS scores) and writes
the full detail (every question / expected / actual / judge reason) to
`eval/results.json` for the peer-review presentation.

The **three-LLM pattern** used here:
1. **Test Generator** (`config.TEST_GENERATOR_MODEL`, default GPT-4o) — reads
   the grounding document and writes test cases + expected answers.
2. **The Chatbot** (`config.GENERATION_MODEL`, default GPT-4o Mini) — the
   system under test.
3. **The Judge** (`config.JUDGE_MODEL`, default a Claude model) —
   intentionally a *different* model from #2 to avoid self-bias, per the lab
   brief.

Dimension 08 (RAGAS) is scored programmatically with the `ragas` library
(faithfulness, answer relevancy, context precision, context recall) rather
than through an LLM judge prompt — see `eval/ragas_eval.py`.

## Known gaps / honest limitations

- The source document does not publish an aggregate placement *percentage*
  (only per-company headcounts), so the grounding prompt is instructed to
  say so rather than compute or invent one.
- Hostel and transport fee amounts are not listed on the public Fee Details
  page (only mentioned as separate admission sub-pages); the chatbot will
  correctly refuse and point to the Admissions Office for those.
- Faculty headcounts are only fully available for the CSE department on the
  public site; other departments' faculty pages weren't scraped in depth.
