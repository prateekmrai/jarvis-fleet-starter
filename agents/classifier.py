"""
agents/classifier.py — your first real agent, end to end (guide §5).

The whole shape of the fleet in miniature: read something, make ONE narrow
decision, write the result, flip the status, and fail safe when the model
returns garbage. Every other agent is a variation on this.
"""
from __future__ import annotations

import os as _os
import sys as _sys
# Put the repo root on sys.path so this runs both as `python -m agents.classifier`
# and as `python agents/classifier.py` — no packaging ceremony either way.
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from common import heartbeat, iter_notes, write_note, INBOX  # noqa: E402
from model import model_call, route  # noqa: E402

# The prompt IS the program. It defines the output space exactly, forbids
# editorialising, and — crucially — gives a tie-break rule so behaviour at the
# ambiguous edges is predictable (guide §5).
CLASSIFIER_SYSTEM_PROMPT = """\
You are a classifier. You are given one captured note. Output exactly one of:
research, draft, someday, noise. Do not explain. Do not add anything.

- research: a question or a topic that needs investigating before anything else.
- draft:    a concrete thing to write, with enough to start now.
- someday:  a real idea, but no urgency.
- noise:    a stray fragment, a duplicate, or something with no usable content.

When genuinely unsure between two, prefer the one that keeps the note alive
(someday over noise, research over draft)."""

VALID_LABELS = {"research", "draft", "someday", "noise"}


def classify(note_text: str) -> str:
    """Return one of the four labels for a note. Fails safe to 'someday'."""
    result = model_call(
        system=CLASSIFIER_SYSTEM_PROMPT,
        user=note_text,
        model=route("classify"),   # high-volume/low-stakes -> cheap/local tier
    )
    label = result.strip().lower()
    if label not in VALID_LABELS:
        # The model WILL occasionally return something outside the four labels.
        # Don't crash and don't guess wildly — default to the safe bucket that
        # keeps the note alive for a human to catch later (guide §5).
        return "someday"
    return label


def run_once() -> str:
    """Classify every raw note in the inbox, flipping each to `classified`.

    This is the daemon-shaped entrypoint. It writes a heartbeat so the
    dashboard can see it ran (guide §9).
    """
    count = 0
    for path, meta, body in iter_notes(INBOX):
        if meta.get("status") != "raw":
            continue
        label = classify(body)
        meta["status"] = "classified"
        meta["category"] = label
        write_note(path, meta, body)
        count += 1
    result = f"classified {count} notes"
    heartbeat("classifier", "idle", result, healthy=True)
    return result


if __name__ == "__main__":
    from common import configure_utf8_stdout

    configure_utf8_stdout()
    print(run_once())
