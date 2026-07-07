"""
memory/store.py — the note store (guide §11).

One fact or one lesson per file, human-readable, with a tiny header. Why
markdown-as-database instead of a proprietary format? It's portable, diffable,
and readable with your own eyes. When memory goes wrong — and it will — you want
to open the actual file, not query a black box.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import MEMORY_DIR, dump_note, ensure_dirs, iter_notes  # noqa: E402


def _slug(text: str) -> str:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return "-".join(words[:6]) or "note"


def add_note(topic: str, note_type: str, body: str) -> Path:
    """Write one lesson/fact to the store. Returns the file path."""
    ensure_dirs()
    path = MEMORY_DIR / f"{_slug(topic)}.md"
    meta = {"type": note_type, "topic": topic}
    path.write_text(dump_note(meta, body.strip()), encoding="utf-8")
    return path


def list_notes() -> list[tuple[Path, dict, str]]:
    """Return every stored note as (path, meta, body)."""
    return list(iter_notes(MEMORY_DIR))
