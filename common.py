"""
common.py — tiny shared plumbing every module leans on.

WHY this exists: the guide's whole philosophy is "plain text on disk, readable
by your own eyes." So the shared helpers here are deliberately dumb: a folder
layout, a hand-rolled frontmatter parser (no YAML dependency — stdlib only),
and a heartbeat writer. Nothing clever. Clever is a liability you have to keep
alive.

Everything is stdlib. No network, no third-party packages.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

# --- Folder layout -----------------------------------------------------------
# All state lives in plain files under the repo root, so you can `cat` any of it
# when an agent misbehaves (guide §4, §11). These are created on demand.
REPO_ROOT = Path(__file__).resolve().parent
INBOX = REPO_ROOT / "inbox"          # capture layer: raw notes land here
STATUS = REPO_ROOT / "status"        # observability: one heartbeat json per agent
ARTIFACTS = REPO_ROOT / "artifacts"  # finished outputs (the weekly digest)
MEMORY_DIR = REPO_ROOT / "memory" / "notes"  # long-term note store (guide §11)

# How long an agent can be silent before the dashboard flags it "stale" (guide §9).
MAX_QUIET_SECONDS = 15 * 60


def ensure_dirs() -> None:
    """Create the on-disk folders if they don't exist yet. Idempotent."""
    for d in (INBOX, STATUS, ARTIFACTS, MEMORY_DIR):
        d.mkdir(parents=True, exist_ok=True)


def now() -> datetime:
    """Timezone-aware 'now' so timestamps compare correctly across machines."""
    return datetime.now(timezone.utc)


def iso(dt: datetime | None = None) -> str:
    return (dt or now()).isoformat()


def parse_ts(text: str) -> datetime:
    """Parse an ISO timestamp back into a datetime (best effort)."""
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


# --- Frontmatter notes -------------------------------------------------------
# A "note" is a markdown file with a tiny `---` header, exactly like the guide
# shows (§4). We parse it by hand instead of pulling in PyYAML: the format is
# trivial (key: value lines), and a zero-dependency repo runs anywhere.

def parse_note(text: str) -> tuple[dict[str, str], str]:
    """Split a frontmatter note into (metadata dict, body string).

    Tolerant on purpose: a file with no frontmatter just returns ({}, whole text),
    because 'keep the data alive' beats 'throw an exception' (guide §5).
    """
    meta: dict[str, str] = {}
    if text.startswith("---"):
        parts = text.split("---", 2)
        # parts == ['', '\n<frontmatter>\n', '\n<body>']
        if len(parts) == 3:
            for line in parts[1].strip().splitlines():
                if ":" in line:
                    key, _, val = line.partition(":")
                    meta[key.strip()] = val.strip()
            return meta, parts[2].lstrip("\n")
    return meta, text


def dump_note(meta: dict[str, str], body: str) -> str:
    """Serialise (metadata, body) back into a frontmatter markdown string."""
    lines = ["---"]
    for key, val in meta.items():
        lines.append(f"{key}: {val}")
    lines.append("---")
    lines.append(body.rstrip() + "\n")
    return "\n".join(lines)


def read_note(path: Path) -> tuple[dict[str, str], str]:
    return parse_note(path.read_text(encoding="utf-8"))


def write_note(path: Path, meta: dict[str, str], body: str) -> None:
    path.write_text(dump_note(meta, body), encoding="utf-8")


def iter_notes(folder: Path):
    """Yield (path, meta, body) for every .md note in a folder, sorted by name."""
    if not folder.exists():
        return
    for path in sorted(folder.glob("*.md")):
        meta, body = read_note(path)
        yield path, meta, body


# --- Heartbeats (observability) ----------------------------------------------
# Every agent drops a small status file when it runs (guide §9). The dashboard
# reads these; a missing/old one is how you notice a silent death.

def heartbeat(agent: str, state: str, last_result: str, healthy: bool = True) -> Path:
    """Write status/<agent>.json — the agent's 'I'm alive and here's what I did'."""
    ensure_dirs()
    path = STATUS / f"{agent}.json"
    path.write_text(
        json.dumps(
            {
                "agent": agent,
                "state": state,
                "last_run": iso(),
                "last_result": last_result,
                "healthy": healthy,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return path


def configure_utf8_stdout() -> None:
    """Force stdout/stderr to UTF-8 inside the entrypoint.

    WHY (guide §15): a script that prints emoji works interactively but crashes
    the moment its output is piped/logged under a cp1252 code page (Windows).
    Reconfiguring the *existing* stream in the main guard is the robust fix —
    not wrapping it at import time.
    """
    for stream in ("stdout", "stderr"):
        obj = getattr(__import__("sys"), stream)
        try:
            obj.reconfigure(encoding="utf-8")  # Python 3.7+
        except (AttributeError, ValueError):
            pass
