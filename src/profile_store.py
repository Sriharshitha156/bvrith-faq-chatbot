"""
Day 5, Session 2 -- Exercises 3, 4, 5: persistent memory, personalization, privacy.

Exercise 3: a simple JSON-file-backed profile store keyed by user_id.
Exercise 4: build_personalized_system_prompt() injects the profile into the
            grounding prompt so responses adapt without the user repeating themselves.
Exercise 5: privacy classification, "Clear my data", and 30-day auto-expiry.

Storage choice: a single JSON file rather than SQLite. For a lab-scale
chatbot with a handful of demo users this avoids adding a DB dependency;
the same schema maps 1:1 onto a SQLite table (user_id as primary key) if you
outgrow a flat file -- see the docstring on UserProfile for the exact fields.
"""
from __future__ import annotations
import datetime as dt
import json
import os
import sys
import threading

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import config

_LOCK = threading.Lock()

# ---------------------------------------------------------------------------
# Exercise 3: profile schema
# ---------------------------------------------------------------------------
# {
#   "user_id": "priya_01",
#   "name": "Priya",
#   "branch_interest": "CSE",
#   "language": "English",
#   "detail_level": "detailed" | "brief",
#   "prior_topics": ["fees", "placements"],
#   "last_session_summary": "Asked about CSE fees and placement stats.",
#   "created_at": "2026-07-01T10:00:00",
#   "last_accessed_at": "2026-07-04T09:30:00"
# }
#
# Deliberately EXCLUDED from the schema (see Exercise 5 classification in
# docs/DAY5_SESSION2.md): full_conversation_transcripts, exact fee amounts
# discussed, and scholarship details are NOT persisted long-term.

DEFAULT_PROFILE_FIELDS = {
    "name": None,
    "branch_interest": None,
    "language": "English",
    "detail_level": "detailed",
    "prior_topics": [],
    "last_session_summary": None,
}


def _load_all() -> dict:
    if not os.path.exists(config.PROFILE_STORE_PATH):
        return {}
    with open(config.PROFILE_STORE_PATH, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}


def _save_all(data: dict):
    os.makedirs(os.path.dirname(config.PROFILE_STORE_PATH), exist_ok=True)
    with open(config.PROFILE_STORE_PATH, "w") as f:
        json.dump(data, f, indent=2)


def get_profile(user_id: str) -> dict:
    """Load a profile (Exercise 3, step 3: 'load at start of session'),
    running the Exercise 5 auto-expiry check first."""
    with _LOCK:
        expire_stale_profiles()
        data = _load_all()
        profile = data.get(user_id)
        if profile is None:
            profile = {"user_id": user_id, "created_at": dt.datetime.now().isoformat(),
                       **DEFAULT_PROFILE_FIELDS}
        profile["last_accessed_at"] = dt.datetime.now().isoformat()
        data[user_id] = profile
        _save_all(data)
        return profile


def update_profile(user_id: str, **fields) -> dict:
    """Merge new facts into a profile (Exercise 3, step 4: 'update at end of session').
    prior_topics is appended-and-deduped rather than overwritten."""
    with _LOCK:
        data = _load_all()
        profile = data.get(user_id, {"user_id": user_id,
                                      "created_at": dt.datetime.now().isoformat(),
                                      **DEFAULT_PROFILE_FIELDS})
        new_topics = fields.pop("new_topics", [])
        for k, v in fields.items():
            if v is not None:
                profile[k] = v
        if new_topics:
            profile["prior_topics"] = sorted(set(profile.get("prior_topics", []) + new_topics))
        profile["last_accessed_at"] = dt.datetime.now().isoformat()
        data[user_id] = profile
        _save_all(data)
        return profile


# ---------------------------------------------------------------------------
# Exercise 5: right to be forgotten
# ---------------------------------------------------------------------------
def clear_profile(user_id: str) -> bool:
    """The 'Clear my data' command. Returns True if a profile was deleted."""
    with _LOCK:
        data = _load_all()
        if user_id in data:
            del data[user_id]
            _save_all(data)
            return True
        return False


def expire_stale_profiles() -> list[str]:
    """Delete any profile not accessed in PROFILE_AUTO_EXPIRE_DAYS days.
    Returns the list of deleted user_ids."""
    data = _load_all()
    cutoff = dt.datetime.now() - dt.timedelta(days=config.PROFILE_AUTO_EXPIRE_DAYS)
    deleted = []
    for user_id, profile in list(data.items()):
        last = profile.get("last_accessed_at") or profile.get("created_at")
        try:
            last_dt = dt.datetime.fromisoformat(last)
        except (TypeError, ValueError):
            continue
        if last_dt < cutoff:
            del data[user_id]
            deleted.append(user_id)
    if deleted:
        _save_all(data)
    return deleted


PRIVACY_NOTICE = (
    "This assistant remembers your name, branch of interest, and language/detail "
    "preferences across sessions, so you don't have to repeat them -- it does NOT "
    "store full conversation transcripts or exact fee figures you've discussed. "
    "Profiles are automatically deleted after 30 days of inactivity. Type "
    "\"clear my data\" at any time to delete your saved profile immediately."
)


# ---------------------------------------------------------------------------
# Exercise 4: personalization
# ---------------------------------------------------------------------------
def build_personalization_block(profile: dict) -> str:
    """A short block to prepend to the grounding/system prompt so the model
    adapts without the user repeating their branch/preferences every turn."""
    if not any(profile.get(k) for k in ("name", "branch_interest", "detail_level", "language")):
        return ""  # no known preferences yet -- behave like a fresh user

    lines = ["KNOWN USER PROFILE (use this to personalize, but still ground facts in CONTEXT):"]
    if profile.get("name"):
        lines.append(f"- The user's name is {profile['name']}.")
    if profile.get("branch_interest"):
        lines.append(
            f"- The user is interested in the {profile['branch_interest']} branch. "
            f"If they ask about 'my branch' or 'the branch I'm interested in' without "
            f"naming it, assume they mean {profile['branch_interest']}."
        )
    if profile.get("detail_level") == "brief":
        lines.append("- The user prefers BRIEF answers -- use short bullet points, not paragraphs.")
    else:
        lines.append("- The user prefers DETAILED answers -- full paragraphs with context are welcome.")
    if profile.get("language") and profile["language"].lower() != "english":
        lines.append(f"- Respond in {profile['language']} where possible.")
    return "\n".join(lines)
