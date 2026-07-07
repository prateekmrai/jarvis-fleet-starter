"""
capture/inbox.py — the dumbest, most important layer (guide §4).

The one rule: capture must be frictionless. One call, no required fields, plain
text on disk. The only cleverness is the `status: raw` frontmatter flag — that
single field is how capture hands a note to the classifier. Everything
downstream keys off it.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

# Allow both `python -m capture.inbox` and imports from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import INBOX, dump_note, ensure_dirs, iso, iter_notes  # noqa: E402


def add_capture(text: str, source: str = "manual") -> Path:
    """Drop a raw note into the inbox. Returns the file path.

    Frictionless by design: you give it a string, it does the filing. The note
    lands as `status: raw`, meaning 'nothing has processed this yet'.
    """
    ensure_dirs()
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S-%f")
    # Guarantee uniqueness: two captures in the same microsecond must NOT collide
    # and silently overwrite each other. Durability is the capture layer's whole
    # job — a note that lands can never vanish (guide §4).
    path = INBOX / f"{stamp}.md"
    n = 1
    while path.exists():
        path = INBOX / f"{stamp}-{n}.md"
        n += 1
    meta = {"captured_at": iso(), "source": source, "status": "raw"}
    path.write_text(dump_note(meta, text.strip()), encoding="utf-8")
    return path


def list_raw() -> list[Path]:
    """Return every note still waiting to be classified (status == raw)."""
    return [p for p, meta, _ in iter_notes(INBOX) if meta.get("status") == "raw"]
