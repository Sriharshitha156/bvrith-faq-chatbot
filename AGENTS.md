# Repository agent instructions

This repository contains the BVRITH College FAQ chatbot project.

## Project purpose
- Build and maintain a Streamlit-based FAQ assistant with RAG, tool usage, memory, privacy handling, logging, and evaluation.
- Keep responses grounded in the knowledge base and avoid inventing facts.

## Key files
- [app.py](app.py) for the main Streamlit interface
- [pages/](pages/) for additional Streamlit pages (dashboard, security console)
- [src/](src/) for core chatbot logic
- [eval/](eval/) for offline and live evaluation tests
- [docs/](docs/) for lab write-ups and setup notes

## Preferred workflow
1. Read the relevant module and the project README before editing.
2. Make the smallest change that addresses the root cause.
3. Verify with the closest relevant command or test.
4. Summarize what changed and how it was verified.

## Common run commands
- `python -m src.ingest`
- `python -m eval.test_edge_cases`
- `python -m eval.test_routing`
- `python -m eval.test_logging`
- `python -m eval.test_multiturn`
- `python -m eval.promptfoo_redteam`
- `streamlit run app.py`

## Environment requirements
- `GITHUB_TOKEN` is required for the chatbot LLM.
- `OPENROUTER_API_KEY` is required for embeddings.

## Notes for agents
- Prefer repository-specific fixes over generic rewrites.
- If a change affects retrieval, tools, memory, privacy, or evaluation, validate it with the nearest relevant test.
- If the user asks for a new feature, first understand the existing architecture before editing.
