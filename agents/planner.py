"""
agents/planner.py — turns a classified note into a plan (guide §6).

The load-bearing discipline: the planner CANNOT build. A planner that's also
allowed to build will skip planning under pressure, exactly like a human on a
deadline. So this agent's only output is a plan — goal, approach, steps, and
open questions with assumed answers — or an explicit kickback when the note is
too thin to plan at all.
"""
from __future__ import annotations

import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from common import heartbeat, iter_notes, write_note, INBOX  # noqa: E402
from model import model_call, route  # noqa: E402

PLANNER_SYSTEM_PROMPT = """\
You are a planner. You are given one classified note. Produce a plan and NOTHING
else. Do not begin the work. The plan must contain:

  Goal:    what 'done' means, concretely.
  Approach: the method, committed to before work starts.
  Steps:   the work broken into checkable pieces.
  Open questions: for EACH one, state your assumed answer so the fleet keeps
                  moving without stalling on ambiguity.

If the note is too thin to plan, do not invent a plan for nothing — reply with
exactly TOO_THIN so it can be kicked back to someday."""

# The sentinel the model returns when a note isn't worth planning.
TOO_THIN = "TOO_THIN"


def plan_note(note_text: str) -> dict:
    """Return {'ok': True, 'plan': str} or {'ok': False, 'reason': 'too_thin'}.

    Fail-safe: not every note deserves a plan. An elaborate plan for a garbage
    note is confident nonsense, which is worse than nothing (guide §6).
    """
    result = model_call(
        system=PLANNER_SYSTEM_PROMPT,
        user=note_text,
        model=route("plan"),
    ).strip()
    if result == TOO_THIN or not result:
        return {"ok": False, "reason": "too_thin"}
    return {"ok": True, "plan": result}


def run_once() -> str:
    """Plan every `classified` research/draft note. Thin notes go back to someday."""
    planned = kicked = 0
    for path, meta, body in iter_notes(INBOX):
        if meta.get("status") != "classified":
            continue
        if meta.get("category") not in ("research", "draft"):
            continue  # someday/noise don't get planned
        outcome = plan_note(body)
        if outcome["ok"]:
            meta["status"] = "planned"
            # Store the plan alongside the original note body.
            new_body = f"{body}\n\n---PLAN---\n{outcome['plan']}"
            write_note(path, meta, new_body)
            planned += 1
        else:
            # Kick it back rather than fabricate a plan (guide §6 fail-safe).
            meta["status"] = "classified"
            meta["category"] = "someday"
            write_note(path, meta, body)
            kicked += 1
    result = f"planned {planned}, kicked back {kicked}"
    heartbeat("planner", "idle", result, healthy=True)
    return result


if __name__ == "__main__":
    from common import configure_utf8_stdout

    configure_utf8_stdout()
    print(run_once())
