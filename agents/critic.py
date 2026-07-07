"""
agents/critic.py — the adversarial reviewer (guide §7). THE key pattern.

A builder cannot reliably catch its own mistakes — the thing that generated the
error also generated the blind spot that hides it. So the fix isn't a better
builder; it's a SECOND, separate agent whose only job is to try to reject the
draft, and it defaults to BLOCK when unsure. The review call routes to the
STRONG tier, because this is the last line of defense before anything ships.
"""
from __future__ import annotations

import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from model import model_call, route  # noqa: E402
from agents.builder import build  # noqa: E402

CRITIC_SYSTEM_PROMPT = """\
You are a critic. You are given a plan and a draft that claims to fulfil it.
Your job is to find what's wrong. Check: does the draft meet the plan's goal?
Did it do every step, or quietly skip one? Did it invent facts, sources, or
counts not supported by the input? Is anything confidently stated that isn't
true?

Output a verdict: pass or block. If block, list the specific problems.
Default to block if you are unsure — a false pass is more expensive than a
false block."""


def review(plan: str, draft: str) -> dict:
    """Return {'verdict': 'pass'|'block', 'notes': str}. Defaults to block."""
    raw = model_call(
        system=CRITIC_SYSTEM_PROMPT,
        user=f"PLAN:\n{plan}\n\nDRAFT:\n{draft}",
        model=route("review"),   # high-stakes -> strongest model
    ).strip().lower()
    if raw.startswith("pass"):
        return {"verdict": "pass", "notes": ""}
    if raw.startswith("block"):
        return {"verdict": "block", "notes": raw}
    # Ambiguous / garbage response -> block. The critic exists to be paranoid;
    # waving things through when uncertain is exactly the failure it prevents.
    return {"verdict": "block", "notes": f"unclear critic response, blocking: {raw!r}"}


def build_and_review(plan: str, source: str) -> dict:
    """Builder drafts, critic reviews adversarially. The core §7 loop."""
    draft = build(plan, source)
    verdict = review(plan, draft)
    if verdict["verdict"] == "block":
        return {"status": "needs_revision", "draft": draft, "notes": verdict["notes"]}
    return {"status": "ready", "draft": draft, "notes": ""}
