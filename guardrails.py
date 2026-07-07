"""
guardrails.py — the answer-vs-act line (guide §14). The most important safety rule.

The failure this prevents: an agent reading a broad "here's your context and
capabilities" instruction as *license to act*, and going and doing something
irreversible when all you wanted was an answer.

The rule, baked in: default to ANSWER. Take a side-effecting action only on an
explicit, unambiguous instruction aimed at that exact action. Broad context is
not broad permission.
"""
from __future__ import annotations

from dataclasses import dataclass


class ActionBlocked(Exception):
    """Raised when a side-effecting action is attempted without explicit approval."""


@dataclass
class Decision:
    allowed: bool
    reason: str


# Verbs that change the world. An agent 'answering' never needs these; an agent
# 'acting' does — and acting must be requested explicitly.
IRREVERSIBLE_VERBS = {"publish", "send", "delete", "pay", "deploy", "overwrite"}


def gate(action: str, *, approved: bool = False, imperative: str = "") -> Decision:
    """Decide whether a side-effecting `action` may proceed.

    An action is allowed ONLY when BOTH are true:
      - `approved` is an explicit True (a distinct 'yes, do this' flag), and
      - `imperative` literally names the action (a specific trigger, not a
        general vibe — "broad context is not broad permission").

    Anything else -> blocked, defaulting to answer. This asymmetry is the point:
    the fleet is eager to draft and reluctant to ship.
    """
    if not approved:
        return Decision(False, f"'{action}' is a side effect; default is answer, not act. No approval flag.")
    if action in IRREVERSIBLE_VERBS and action.lower() not in imperative.lower():
        return Decision(False, f"'{action}' is irreversible; the go-ahead must name it explicitly.")
    return Decision(True, f"'{action}' explicitly approved.")


def require(action: str, *, approved: bool = False, imperative: str = "") -> None:
    """Enforce the gate: raise ActionBlocked unless the action is permitted.

    Call this at the top of any function that touches the outside world. In
    tests, side-effecting verbs stay inert because nothing passes `approved`.
    """
    decision = gate(action, approved=approved, imperative=imperative)
    if not decision.allowed:
        raise ActionBlocked(decision.reason)
