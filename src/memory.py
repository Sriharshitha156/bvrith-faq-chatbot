"""
Day 5, Session 2 -- Exercises 1 & 2: short + medium-term memory.

ConversationMemory keeps a growing messages list (Exercise 1's fix for the
multi-turn failure) and, once it grows past SUMMARIZE_EVERY_N_TURNS,
compresses everything older than the last SHORT_TERM_TURNS_VERBATIM turns
into a running summary paragraph (Exercise 2), so long conversations don't
blow the context window or confuse the model with 25+ raw turns.
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import config
from src.llm_provider import get_chat_llm

SUMMARY_SYSTEM_PROMPT = """Summarize the following BVRIT chatbot conversation into a \
single dense paragraph for use as conversation memory. You MUST preserve, if present:
- The user's name
- Which branches/topics they asked about
- Key facts discussed (specific fee amounts, dates, figures)
- Any stated preferences (e.g. "prefers brief answers", "wants English")
- Any unresolved questions or follow-up threads

Be concise but do not drop any of the five items above if they appear. Do not add
facts that were not in the conversation.
"""


def _rough_token_count(text: str) -> int:
    """Cheap token estimate (~4 chars/token) so Exercise 2's before/after
    token comparison doesn't require an extra tiktoken dependency call."""
    return max(1, len(text) // 4)


class ConversationMemory:
    """
    messages: list of {"role": "user"|"assistant", "content": str}
    running_summary: str | None -- summary of everything older than the
        verbatim window, updated every SUMMARIZE_EVERY_N_TURNS turns.
    """

    def __init__(self):
        self.messages: list[dict] = []
        self.running_summary: str | None = None
        self.turns_since_last_summary = 0

    def add_turn(self, role: str, content: str):
        self.messages.append({"role": role, "content": content})
        if role == "assistant":
            self.turns_since_last_summary += 1
            if self.turns_since_last_summary >= config.SUMMARIZE_EVERY_N_TURNS:
                self.summarize_older_turns()

    def raw_char_count(self) -> int:
        return sum(len(m["content"]) for m in self.messages) + len(self.running_summary or "")

    def raw_token_estimate(self) -> int:
        return _rough_token_count(
            "".join(m["content"] for m in self.messages) + (self.running_summary or "")
        )

    def summarize_older_turns(self):
        """
        Compress everything except the last SHORT_TERM_TURNS_VERBATIM messages
        into self.running_summary, folding in any prior running_summary so
        information isn't lost across repeated summarization cycles.
        """
        keep_n = config.SHORT_TERM_TURNS_VERBATIM
        if len(self.messages) <= keep_n:
            return  # nothing old enough to summarize yet

        older = self.messages[:-keep_n]
        recent = self.messages[-keep_n:]

        before_tokens = self.raw_token_estimate()

        transcript = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in older)
        if self.running_summary:
            transcript = f"PRIOR SUMMARY: {self.running_summary}\n\n{transcript}"

        llm = get_chat_llm(temperature=0.0)
        response = llm.invoke([
            {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
            {"role": "user", "content": transcript},
        ])

        self.running_summary = response.content
        self.messages = recent
        self.turns_since_last_summary = 0

        after_tokens = self.raw_token_estimate()
        return {"before_tokens": before_tokens, "after_tokens": after_tokens}

    def as_prompt_history(self) -> list[dict]:
        """What gets sent to the LLM: an optional summary line + verbatim recent turns."""
        history = []
        if self.running_summary:
            history.append({
                "role": "user",
                "content": f"[Conversation summary so far: {self.running_summary}]",
            })
        history.extend(self.messages)
        return history
