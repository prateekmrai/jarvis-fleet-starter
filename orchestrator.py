"""
orchestrator.py — the conductor for a multi-step job (guide §8).

Deliberately a PLAIN SCRIPT, not a smart agent. When the sequence of steps is
known (gather -> build -> review), a dumb script that calls each in order is
more reliable than an agent that might get creative and skip a step. Add
intelligence only where the *path* genuinely varies.

The single hardest-won lesson here: judge success by the ARTIFACT, never by the
exit code. A process can exit 0 and produce nothing. So the success check asks
'does the artifact exist and look right?' — not 'did the call return cleanly?'.
"""
from __future__ import annotations

from pathlib import Path

from common import ARTIFACTS, INBOX, ensure_dirs, heartbeat, iter_notes
from agents.critic import build_and_review
from guardrails import require, ActionBlocked
from notify import notify


def gather_week() -> list[str]:
    """Collect the planned notes that make up this week's digest input."""
    items = []
    for _path, meta, body in iter_notes(INBOX):
        if meta.get("status") == "planned":
            # The note body holds the original idea before the ---PLAN--- marker.
            idea = body.split("---PLAN---")[0].strip()
            first_line = idea.splitlines()[0] if idea else idea
            items.append(first_line)
    return items


def _thinnest_plan() -> str:
    """Any one plan is enough to steer the build; grab the first planned note's."""
    for _path, meta, body in iter_notes(INBOX):
        if meta.get("status") == "planned" and "---PLAN---" in body:
            return body.split("---PLAN---", 1)[1].strip()
    return "Goal: a short weekly digest.\nSteps:\n1. Summarise the saved items."


def looks_complete(artifact: str) -> bool:
    """Cheap sanity check on the OUTPUT (guide §8).

    Not clever — it just has to exist. 'The call returned' and 'the work is done'
    are different claims, and only this one matters.
    """
    if not artifact or not artifact.strip():
        return False
    if "# Weekly Digest" not in artifact:  # the section the plan called for
        return False
    if len(artifact.split()) < 15:          # roughly the right length
        return False
    return True


def escalate(message: str) -> str:
    """Failure path: tell a human instead of pretending success."""
    notify(f"ESCALATION: {message}")
    heartbeat("orchestrator", "error", message, healthy=False)
    return "escalated"


def save_digest(artifact: str, *, approved: bool = False, imperative: str = "") -> Path:
    """Write the digest to artifacts/. Saving is a side effect, so it's gated.

    In the demo we pass an explicit approval + imperative for THIS action only.
    In tests, without approval, this stays inert (guide §14).
    """
    require("overwrite", approved=approved, imperative=imperative)
    ensure_dirs()
    path = ARTIFACTS / "weekly-digest.md"
    path.write_text(artifact, encoding="utf-8")
    return path


def run_digest_job(*, save_approved: bool = False) -> dict:
    """Run the whole digest chain. Returns a result dict; heartbeats as it goes."""
    heartbeat("orchestrator", "running", "starting digest job")
    inputs = gather_week()
    if not inputs:
        return {"status": escalate("no planned notes to build a digest from")}

    plan = _thinnest_plan()
    source = "\n".join(f"- {item}" for item in inputs)
    result = build_and_review(plan, source)
    artifact = result.get("draft")

    # SUCCESS IS DEFINED BY THE ARTIFACT — not by any call 'returning cleanly'.
    if not artifact or not looks_complete(artifact):
        return {"status": escalate("digest job produced no usable draft"), "notes": result.get("notes")}

    if result["status"] == "needs_revision":
        # Critic blocked. Park for a human rather than shipping (guide §7).
        return {"status": escalate(f"critic blocked the digest: {result['notes']}")}

    saved = None
    if save_approved:
        # Explicit, action-specific go-ahead for the one irreversible step.
        try:
            saved = save_digest(artifact, approved=True, imperative="overwrite the weekly digest")
        except ActionBlocked as exc:
            return {"status": escalate(f"save blocked by guardrail: {exc}")}
        notify("weekly digest is ready for review")

    heartbeat("orchestrator", "idle", "digest job complete", healthy=True)
    return {"status": "done", "artifact": artifact, "path": saved}


if __name__ == "__main__":
    from common import configure_utf8_stdout

    configure_utf8_stdout()
    print(run_digest_job(save_approved=True))
