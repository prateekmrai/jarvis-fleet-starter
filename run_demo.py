"""
run_demo.py — the whole five-stage loop, end to end, in one command.

    python run_demo.py

Runs with NO API key and NO network: the mock model in model.py serves every
tier. It drops a few example captures into the inbox, then walks:

    capture -> classify -> plan -> build -> critic -> orchestrator -> observe

...and produces a real artifact: artifacts/weekly-digest.md. Along the way it
demonstrates the guardrail (a blocked-then-approved irreversible action), memory
+ recall, the dashboard, notifications, and the watchdog resilience demo.

Everything prints what it did, so you can watch the loop work.
"""
from __future__ import annotations

import shutil

from common import INBOX, STATUS, ARTIFACTS, MEMORY_DIR, configure_utf8_stdout, ensure_dirs, iter_notes
from capture import add_capture
from agents import classifier, planner
from orchestrator import run_digest_job
from guardrails import gate
from memory import add_note
from recall import recall
from dashboard import dashboard_state, render_text, write_html
from notify import notify
import watchdog


def _banner(title: str) -> None:
    print(f"\n=== {title} ===")


def _reset_state() -> None:
    """Start each demo run from a clean slate so it's reproducible."""
    for d in (INBOX, STATUS, ARTIFACTS, MEMORY_DIR):
        if d.exists():
            shutil.rmtree(d)
    ensure_dirs()


EXAMPLE_CAPTURES = [
    "Draft a weekly digest that summarizes the best threads I saved this week.",
    "How does bind-test liveness beat connect-test for watchdogs? Research this.",
    "Write up a short post about routing model calls by stakes, not by hype.",
    "ok",  # a two-word fragment -> should be classified as noise
    "A someday idea: a personal reading-list newsletter, no rush on this one.",
]


def main() -> int:
    configure_utf8_stdout()  # guide §15: safe under piped/cp1252 output
    _reset_state()

    # --- Stage 1: CAPTURE ---------------------------------------------------
    _banner("1. CAPTURE  (drop raw ideas into the inbox)")
    for text in EXAMPLE_CAPTURES:
        path = add_capture(text)
        print(f"  captured -> {path.name}: {text[:60]}")

    # --- Stage 2: CLASSIFY --------------------------------------------------
    _banner("2. CLASSIFY  (label each raw note; fail safe to someday)")
    print(f"  classifier: {classifier.run_once()}")
    for _p, meta, body in iter_notes(INBOX):
        print(f"    [{meta.get('category','?'):<8}] {body.splitlines()[0][:55]}")

    # --- Stage 3: PLAN ------------------------------------------------------
    _banner("3. PLAN  (research/draft notes -> plans; thin notes kicked back)")
    print(f"  planner: {planner.run_once()}")

    # --- Stage 4 + 5: BUILD + CRITIC via the ORCHESTRATOR -------------------
    _banner("4/5. BUILD + CRITIC  (orchestrator judges by the ARTIFACT)")
    # The orchestrator saves the digest — an irreversible write — only because we
    # pass explicit approval for that ONE action here (guide §14).
    result = run_digest_job(save_approved=True)
    print(f"  orchestrator result: {result['status']}")
    if result.get("path"):
        print(f"  artifact written -> {result['path']}")

    # --- Guardrail demo: answer-vs-act -------------------------------------
    _banner("GUARDRAIL  (side effects need an explicit, action-specific go-ahead)")
    blocked = gate("publish", approved=False)
    print(f"  publish without approval -> allowed={blocked.allowed} ({blocked.reason})")
    ok = gate("publish", approved=True, imperative="publish the digest now")
    print(f"  publish WITH explicit go-ahead -> allowed={ok.allowed} ({ok.reason})")

    # --- Memory + recall ----------------------------------------------------
    _banner("MEMORY + RECALL  (plain-text notes + keyword recall)")
    add_note("watchdog liveness", "lesson",
             "Check daemon liveness by bind-testing the port, not by connecting. "
             "A hung process still accepts connections, so connect-tests report zombies as healthy.")
    add_note("model routing", "lesson",
             "Route by stakes: cheap/local model for high-volume low-stakes work, "
             "strong model for rare high-stakes review.")
    hits = recall("how should the watchdog check if a daemon is alive?", k=2)
    for h in hits:
        print(f"  recall hit (score {h['score']}): {h['topic']}")

    # --- Observe: dashboard -------------------------------------------------
    _banner("6. OBSERVE  (heartbeats -> dashboard, with a stale check)")
    print(render_text(dashboard_state()))
    print(f"  wrote {write_html()}")

    # --- Notify ------------------------------------------------------------
    _banner("NOTIFY  (the fleet's one outbound voice — stubbed to print)")
    notify("demo complete: weekly digest is ready for review")

    # --- Watchdog resilience demo ------------------------------------------
    _banner("WATCHDOG  (bind-test liveness, restart-breaker, singleton lock)")
    wd = watchdog.demo()
    print(f"  breaker tripped after storm: {wd['breaker_tripped']}; "
          f"singleton refused 2nd copy: {not wd['singleton_second']}")

    _banner("DONE")
    digest = ARTIFACTS / "weekly-digest.md"
    if digest.exists() and result["status"] == "done":
        print(f"  SUCCESS: end-to-end loop produced {digest}")
        return 0
    print("  FAILURE: no digest artifact produced")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
