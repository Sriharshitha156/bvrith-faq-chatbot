# Day 5, Session 3 — Observability & Production Hardening

**Code:** `src/logging_wrapper.py` (Ex 1), sidebar dashboard in `app.py` (Ex 2),
`src/alerts.py` (Ex 3), `src/ab_testing.py` + `eval/test_ab_grounding.py` (Ex 4).
Exercise 5 is a pure log-analysis exercise (data given in the brief) — the
diagnosis is below.

## Exercise 1 — Logging wrapper

`logged_llm_call(llm, messages, call_type)` wraps every `.invoke()` call
project-wide (chat turns in `agentic_chain.py`, and it's the natural place to
route summarization/judge calls through too) and records the 7 required
fields: `timestamp`, `model`, `input_tokens`, `output_tokens`,
`latency_seconds`, `estimated_cost_usd`, `status`. Every entry is appended
to `logs/llm_calls.jsonl` (persists across restarts) and to the in-memory
`SESSION_LOG` list (feeds the Exercise 2 dashboard). `eval/test_logging.py`
runs 5 varied queries and prints which was slowest/costliest with a one-line
explanation (usually: most retrieved context = most input tokens = both
slowest and costliest, since latency and cost both scale with token count).

**Cost estimate caveat:** `PRICE_PER_1K_INPUT_TOKENS_USD` /
`_OUTPUT_TOKENS_USD` in `config.py` are approximate GPT-4o mini list prices —
update them if OpenAI/GitHub Models pricing changes, and note that GitHub
Models' free/included-usage billing may not map 1:1 to OpenAI's list price
at all (check your GitHub plan's model-usage terms); treat this as a
*relative* cost signal for spotting outliers, not an exact invoice.

## Exercise 2 — Session Stats dashboard

The sidebar in `app.py` shows total queries, avg/P95 latency, total cost,
total tokens, and error count via `st.metric()`, recomputed from
`session_summary()` after every turn (Streamlit reruns the script on each
interaction, so the sidebar is naturally "live"). Streamlit's `st.metric()`
delta arrows need a manually-tracked previous value if you want the
red/green comparison against the *previous single query* rather than the
running average — an easy extension: store `stats` from the prior render in
`st.session_state.prev_stats` and pass `delta=stats[k] - prev_stats[k]`.

## Exercise 3 — Threshold alerts + input validation

`src/alerts.py`:
- `validate_input()` rejects anything over `MAX_INPUT_CHARS` (2000) before it
  ever reaches the LLM — this is the direct fix for the Wednesday incident in
  Exercise 5 below.
- `check_alerts()` runs the three threshold checks (latency > 10s, cost/query
  > $0.10, rolling error rate > 5% over the last 20 calls) against the log
  and returns warning strings that `app.py` renders via `st.warning()`
  directly under the chat response that triggered them.

## Exercise 4 — A/B test the grounding prompt

`src/ab_testing.py` defines Version A (the existing prompt) and Version B
(adds a rigid `[Section, Page]` citation requirement, a fixed refusal
sentence, and a ban on inference). `assign_version()` does a seeded 50/50
split; `eval/test_ab_grounding.py` runs 10 questions twice each (20 total)
and reports citation rate and refusal rate per version, plus flags which
refusals are *correct* (question genuinely isn't in the document — e.g.
"placement percentage" and "hostel fee" aren't published) versus
*incorrect over-refusals* (the strict wording of Version B causing it to
decline something that IS actually in the document, like the contact email).
Run it and inspect `eval/ab_test_results.json` for the specific pattern in
your live run.

## Exercise 5 — Detect and diagnose a production problem from logs

### Anomaly 1: Wednesday's cost spike ($4.82 vs a normal ~$0.30)

- **Root cause:** 3 queries had `input_tokens > 15,000` versus a normal
  ~1,200 — someone (or something) sent an abnormally large input, most
  likely a user pasting an entire document/syllabus as a "question," or a
  bug that concatenated retrieved context multiple times into one prompt.
  At GitHub/OpenAI's per-token pricing, 15,000+ input tokens on 3 calls
  alone accounts for the $4.40 of the $4.82 total — consistent with an
  input-size problem, not a volume problem (query count that day was normal).
- **Metric that would have caught it:** `input_tokens` per call (or
  `estimated_cost_usd` per call), not just the daily total — a *per-query*
  outlier, invisible in an aggregate daily cost number until it's added up.
- **Alert threshold:** exactly the one already implemented in
  `config.ALERT_COST_PER_QUERY_USD` (0.10 USD) — a per-query cost alert,
  not just a daily budget alert, would have fired on all 3 queries the
  moment they happened, not at end-of-day reconciliation.
- **Production fix:** the Exercise 3 input-length validator
  (`validate_input()`, `MAX_INPUT_CHARS = 2000`) rejects the oversized input
  before it reaches the LLM at all — this is a direct, already-implemented
  fix for this exact incident.

### Anomaly 2: Friday's latency + error spike (8.5s avg, 12 errors, all RateLimitError, 4–5 PM)

- **Root cause:** all 12 errors are `RateLimitError` clustered in a single
  hour, with latency outside that window normal (2.4s) — this is a rate
  limit being hit on the model provider's API during a burst of traffic
  (likely a predictable peak, e.g. end-of-day student usage, or a batch
  process — like the eval suite or a class demo — running concurrently with
  live traffic), not a general model slowdown or a code regression.
- **Metric that would have caught it:** error *rate* in a rolling window
  (not just a raw daily error count), specifically errors bucketed by error
  *type* (`RateLimitError` vs other) and by *hour*, so a hard 1-hour cluster
  stands out instead of being averaged into "12 errors this week."
- **Alert threshold:** exactly `config.ALERT_ERROR_RATE_THRESHOLD` (5% over
  the last 20 calls) — with a rolling window this tight, the alert would
  fire within the first few minutes of the 4 PM cluster, not after the fact.
- **Production fix:** add client-side retry with exponential backoff on
  `RateLimitError` specifically (most rate limits clear within seconds), and
  consider a request queue / concurrency cap during known peak hours so the
  chatbot backs off gracefully instead of throwing errors to users.

### Dashboard sketch

A single "Production Health" view with:
- A daily bar chart of **total cost**, with a second overlaid line for
  **max single-query cost** that day (Wednesday's spike is invisible in a
  cost-per-day bar alone but obvious the moment you add the per-query max).
- An hourly heatmap (day × hour) of **error count**, so Friday's 4–5 PM
  cluster appears as a single hot cell instead of being smeared across
  "12 errors this week."
- A latency percentile chart (P50/P95) per day, since Friday's *average*
  (8.5s) already looks alarming, but P95 would show whether it's "everything
  got slower" or "a subset of requests timed out entirely."

### Explaining it to the dean (non-technical paragraph)

On Wednesday, a handful of unusually large questions — likely someone pasting
in a whole document instead of asking a short question — briefly drove up our
running costs for that day; we've now added a simple check that politely asks
students to shorten very long messages before they're sent, so this can't
happen again. On Friday, during a one-hour busy period in the late afternoon,
our chatbot's provider temporarily limited how many questions we could send
it at once, which caused a short cluster of failed responses and slower
replies during that hour only — outside that hour, the service ran normally
all week. We're adding both a monitoring alert that flags this kind of spike
within minutes (instead of finding out at the end of the day) and a
retry-and-back-off mechanism so a brief provider slowdown doesn't turn into
visible errors for students.
