"""
agents/builder.py — the part everyone thinks is the whole job (guide §7).

The builder takes a plan + source and drafts the artifact. It is intentionally
NOT the last word: everything it produces goes to the critic next. The builder
is eager to draft; the critic is the one reluctant to ship.
"""
from __future__ import annotations

import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from model import model_call, route  # noqa: E402

BUILDER_SYSTEM_PROMPT = """\
You are a writer/builder. You are given a plan and the source material it refers
to. Produce the artifact the plan describes — here, a short weekly digest.
Follow the plan's steps. Only use facts present in the source; do not invent
counts, sources, or details."""


def build(plan: str, source: str) -> str:
    """Draft the artifact from a plan and its source material."""
    return model_call(
        system=BUILDER_SYSTEM_PROMPT,
        user=f"PLAN:\n{plan}\n\nSOURCE:\n{source}",
        model=route("build"),   # mid tier — the critic is the real gate
    )
