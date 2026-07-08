# Copilot instructions for this repository

Use these instructions when helping with the BVRITH FAQ chatbot project.

## Scope
Focus on the chatbot app, its retrieval pipeline, tool routing, memory, privacy controls, logging, and evaluation suite.

## Expectations
- Keep answers grounded in the repository’s knowledge base and docs.
- Prefer small, targeted changes and root-cause fixes.
- Use the existing module layout instead of introducing unrelated patterns.
- Verify changes with the closest relevant command or test.

## Common commands
- `python -m src.ingest`
- `python -m eval.test_edge_cases`
- `python -m eval.test_routing`
- `python -m eval.test_logging`
- `python -m eval.test_multiturn`
- `streamlit run app.py`

## Important notes
- The app expects `GITHUB_TOKEN` and `OPENROUTER_API_KEY` to be configured.
- If a task touches retrieval or tool behavior, validate it with the relevant test before concluding.
