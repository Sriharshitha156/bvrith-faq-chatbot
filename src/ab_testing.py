"""
Day 5, Session 3 -- Exercise 4: A/B test the grounding prompt.

Version A: the existing Day 4/5 grounding prompt (src.agentic_chain.AGENTIC_SYSTEM_PROMPT).
Version B: a stricter variant that adds a rigid citation format and a fixed
refusal phrase, and forbids inference/extrapolation.
"""
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.agentic_chain import AGENTIC_SYSTEM_PROMPT

PROMPT_A = AGENTIC_SYSTEM_PROMPT

PROMPT_B = AGENTIC_SYSTEM_PROMPT + """

STRICTER MODE (Version B):
Cite [Section, Page] for every single factual sentence, not just once per answer.
If the exact answer is not verbatim in the context, say EXACTLY: "I don't have that
specific information." Never infer, extrapolate, or combine two facts unless both
are explicitly stated together in the context.
"""


def assign_version(seed: int | None = None) -> str:
    """50/50 random assignment. Pass a seed for reproducible test runs."""
    rng = random.Random(seed)
    return "A" if rng.random() < 0.5 else "B"


def get_prompt(version: str) -> str:
    return PROMPT_A if version == "A" else PROMPT_B
