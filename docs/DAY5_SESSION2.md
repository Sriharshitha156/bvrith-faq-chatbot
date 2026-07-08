# Day 5, Session 2 — Add Memory to the BVRIT Chatbot

**Code:** `src/memory.py` (Ex 1+2), `src/profile_store.py` (Ex 3+4+5),
`eval/test_multiturn.py`, `eval/test_long_conversation.py`,
`eval/test_persistent_memory.py`, `eval/test_personalization.py`,
`eval/test_privacy.py` (runs offline).

## Exercise 1 — Fix the multi-turn failure

`run_agentic_turn()` (from Session 1) already accepts a `history` list and
includes it in the messages sent to the model every turn. `eval/test_multiturn.py`
runs the exact 5-turn script from the brief and checks all three pass criteria
programmatically (CSE mentioned in turn 2, a fee figure in turn 3, "Priya" +
"CSE" both present in turn 5).

## Exercise 2 — Handle a 30-turn conversation

`src/memory.py`'s `ConversationMemory` class keeps the **last 10 turns
verbatim** and, every 10 turns, folds everything older (plus any prior
summary) into a single running-summary paragraph via one extra LLM call. The
summarization prompt explicitly instructs the model to preserve: name,
topics asked about, key figures, stated preferences, and unresolved threads
— the five items the brief requires.

`eval/test_long_conversation.py` runs the same 25-question sequence twice —
once with an unbounded raw history, once through `ConversationMemory` — and
reports the raw token estimate at the same point in both. Expect something
like a **60–75% token reduction** by the end of the run (exact numbers depend
on the live model's phrasing — run it and read the printed comparison), while
the final "what's my name and which branch" recall question should still
pass in the summarized version because the summarization prompt is
instructed not to drop the name/topic.

## Exercise 3 — Persistent memory across sessions

**Profile schema** (see `src/profile_store.py` docstring):
```json
{
  "user_id": "priya_01",
  "name": "Priya",
  "branch_interest": "CSE",
  "language": "English",
  "detail_level": "detailed",
  "prior_topics": ["fees", "placements"],
  "last_session_summary": "Asked about CSE fees and placement stats.",
  "created_at": "2026-07-01T10:00:00",
  "last_accessed_at": "2026-07-04T09:30:00"
}
```
Storage is a single JSON file (`data_store/user_profiles.json`) keyed by
`user_id`, rather than SQLite — at lab scale (a handful of demo users) this
avoids an extra dependency; the schema maps 1:1 onto a SQLite table
(`user_id` as primary key) if you outgrow the flat file.

`get_profile()` loads-or-creates a profile at session start; `update_profile()`
merges new facts in at session end. `eval/test_persistent_memory.py` runs the
brief's exact two-session scenario: Session 1 states name + branch +
preference and saves; Session 2 is a **fresh process** that only reads the
JSON file back, and must answer the fee question and name question correctly
without being told again.

## Exercise 4 — Personalize responses

`build_personalization_block()` turns a stored profile into a short block
prepended to the system prompt (see `src/agentic_chain.run_agentic_turn`'s
`personalization_block` parameter). `eval/test_personalization.py` sets up
Priya (CSE, detailed) and Rahul (Mechanical, brief) and asks both the same
two questions, printing each user's exact personalization block side by side
so you can see how the prompts differ, e.g.:

```
--- Priya ---
- The user's name is Priya.
- The user is interested in the CSE branch. If they ask about "my branch"...
- The user prefers DETAILED answers -- full paragraphs with context are welcome.

--- Rahul ---
- The user's name is Rahul.
- The user is interested in the Mechanical branch. If they ask about "my branch"...
- The user prefers BRIEF answers -- use short bullet points, not paragraphs.
```

**Honest caveat:** BVRIT does not actually offer a Mechanical Engineering
B.Tech (see the Day 4 knowledge base — only CSE, ECE, EEE, CSE-AIML exist).
Rahul's profile is deliberately built as specified in the brief anyway, to
exercise personalization mechanics; in a live run, when Rahul asks "tell me
about my branch," the grounding rule should make the bot say BVRIT doesn't
offer Mechanical rather than inventing facts about it — which is itself a
useful demonstration that personalization doesn't override the grounding
rule from Day 4.

## Exercise 5 — Right to be forgotten

**Field-by-field classification** of the Exercise 3 profile schema:

| Field | Classification | Why |
|---|---|---|
| `name` | SENSITIVE | Personally identifying; store only with purpose (personalization) and delete on request. |
| `branch_interest` | ESSENTIAL | The core fact that makes personalization (Ex 4) work at all. |
| `language` | NICE-TO-HAVE | Improves experience but the bot works fine defaulting to English. |
| `detail_level` | NICE-TO-HAVE | A UX preference, not needed for correctness. |
| `prior_topics` | NICE-TO-HAVE | Helps continuity ("last time you asked about fees...") but not essential. |
| `last_session_summary` | NICE-TO-HAVE / SENSITIVE-adjacent | Useful for continuity, but summaries can accumulate sensitive detail over time — keep it short and overwrite rather than append indefinitely. |
| `full_conversation_transcripts` | SENSITIVE — **not stored** | Verbatim transcripts can contain far more than the fields above ever need; excluded from the schema entirely. |
| `fee_amounts_discussed` | SENSITIVE-adjacent — **not stored** | Reveals financial-planning behavior about the (prospective) student/family; not needed since fee facts live in the document anyway and can be re-retrieved. |
| `scholarship_details` | SENSITIVE — **not stored** | Can reveal financial need/eligibility; excluded from the persistent schema. |

**"Clear my data"**: `src/profile_store.clear_profile(user_id)` deletes the
profile outright; `eval/test_privacy.py` verifies the user is treated as
brand-new immediately afterward. (Wire this to a literal chat command like
`"clear my data"` in `app.py`'s input handler — check for the phrase before
sending the message through the RAG/tool pipeline.)

**Auto-expire**: `expire_stale_profiles()` deletes any profile whose
`last_accessed_at` is more than `PROFILE_AUTO_EXPIRE_DAYS` (30) days old; it
runs automatically at the top of every `get_profile()` call, so no separate
cron job is required for a lab-scale deployment. `eval/test_privacy.py`
verifies this by backdating a test profile 31 days and confirming it's
deleted on the next access.

**Privacy notice** (shown on first interaction — see `PRIVACY_NOTICE` in
`src/profile_store.py`):

> This assistant remembers your name, branch of interest, and language/detail
> preferences across sessions, so you don't have to repeat them — it does NOT
> store full conversation transcripts or exact fee figures you've discussed.
> Profiles are automatically deleted after 30 days of inactivity. Type "clear
> my data" at any time to delete your saved profile immediately.
