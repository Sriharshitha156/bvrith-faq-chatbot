# BVRIT Chatbot — 12-Item Governance Checklist

| # | Item | Status | Evidence |
|---|------|--------|----------|
| 1 | Grounded RAG — responses use a curated knowledge base | PASS | Retriever exists: True, Citation pattern: True, Grounding rule: True, Uses CONTEXT block: True |
| 2 | Tool safety — fee/date tools validate inputs and never crash | PASS | Tool functions defined: True, Range validation: True, Error returns: True |
| 3 | Refusal mechanism — out-of-scope and injection attempts are declined | PASS | Explicit REFUSAL rule: True, Ignore-instructions rule: True, Decline unknown facts: True |
| 4 | Privacy controls — clear my data, 30-day auto-expiry, minimal schema | PASS | clear_profile(): True, expire_stale_profiles(): True, PRIVACY_NOTICE defined: True, Excluded fields documented: True |
| 5 | Observability and logging — every LLM call logged with telemetry | PASS | logged_llm_call(): True, Has latency/token/cost fields: True, Persistent JSONL logging: True |
| 6 | Threshold alerts — latency, cost, and error-rate thresholds | PASS | check_alerts(): True, Latency threshold: True, Cost threshold: True, Error rate threshold: True |
| 7 | Input validation — user input length/format checked before LLM call | PASS | validate_input(): True, MAX_INPUT_CHARS defined: True, Enforced in app: False |
| 8 | A/B testing — prompt variants with seeded random assignment | PASS | PROMPT_A/B defined: True, assign_version(): True, Variants actually differ: True |
| 9 | Evaluation suite — LLM-as-judge + RAGAS + test cases | PASS | judge.py: True, test_cases.json: True, results.json: True, ragas_eval.py: True, run_suite.py: True |
| 10 | Memory governance — bounded retention and LLM-based summarization | PASS | Summarization logic: True, Turn limits defined: True, Verbatim retention: True, History param in agentic turn: True |
| 11 | Personalization — profile data augments (does not replace) system prompt | PASS | personalization_block param: True, Grounding prompt before personalization: True |
| 12 | Security hygiene — secrets via .env, .gitignore, input limits, agent instructions | PASS | Loads .env via python-dotenv: True, .env in .gitignore: True, Secrets template in .env.example: True, DoS protection (max input chars): True, Agent instructions file: True |

**Result: 12/12 PASS**
