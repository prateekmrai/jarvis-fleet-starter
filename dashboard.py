"""
dashboard.py — give the fleet a face (guide §9, the 'observe' stage).

Every agent drops a small status/<name>.json heartbeat when it runs. The
dashboard reads them all and renders a table: green if healthy and recently
seen, red if it errored OR went quiet. That STALE check is the quiet hero — it
catches the silent death (an agent that just stopped writing heartbeats), which
is exactly the transcript-bloat crash from the guide's cold open.

No framework, no database, no cloud. A static HTML writer is the whole thing.
"""
from __future__ import annotations

import json
from pathlib import Path

from common import ARTIFACTS, MAX_QUIET_SECONDS, STATUS, now, parse_ts


def dashboard_state() -> list[dict]:
    """Read every heartbeat and annotate each with a `stale` flag."""
    agents = []
    if STATUS.exists():
        for f in sorted(STATUS.glob("*.json")):
            try:
                s = json.loads(f.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            try:
                quiet = (now() - parse_ts(s.get("last_run", ""))).total_seconds()
            except (ValueError, TypeError):
                quiet = float("inf")
            # Red if it reported unhealthy OR it simply stopped reporting.
            s["stale"] = quiet > MAX_QUIET_SECONDS
            s["ok"] = bool(s.get("healthy", False)) and not s["stale"]
            agents.append(s)
    return agents


def render_text(agents: list[dict]) -> str:
    """Plain-text table for the console."""
    if not agents:
        return "(no heartbeats yet)"
    rows = ["  STATUS  AGENT          LAST RESULT", "  ------  -----          -----------"]
    for a in agents:
        light = "GREEN " if a["ok"] else "RED   "
        rows.append(f"  {light}  {a['agent']:<13}  {a.get('last_result','')}")
    return "\n".join(rows)


def render_html(agents: list[dict]) -> str:
    """A single self-contained static page. Red rows for stale/unhealthy."""
    cells = []
    for a in agents:
        color = "#1a7f37" if a["ok"] else "#cf222e"
        label = "healthy" if a["ok"] else ("stale" if a.get("stale") else "unhealthy")
        cells.append(
            f"<tr><td><span style='color:{color}'>&#9679;</span> {label}</td>"
            f"<td>{a['agent']}</td><td>{a.get('last_run','')}</td>"
            f"<td>{a.get('last_result','')}</td></tr>"
        )
    body = "\n".join(cells) or "<tr><td colspan=4>(no heartbeats yet)</td></tr>"
    return (
        "<!doctype html><meta charset='utf-8'><title>Fleet dashboard</title>"
        "<style>body{font-family:system-ui,sans-serif;margin:2rem;}"
        "table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:.4rem .8rem;text-align:left}</style>"
        "<h1>Content-ops fleet</h1><table>"
        "<tr><th>Status</th><th>Agent</th><th>Last run</th><th>Last result</th></tr>"
        f"{body}</table>"
    )


def write_html(path: Path | None = None) -> Path:
    """Render the current state to a static HTML file. Returns its path."""
    path = path or (ARTIFACTS / "dashboard.html")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_html(dashboard_state()), encoding="utf-8")
    return path


if __name__ == "__main__":
    from common import configure_utf8_stdout

    configure_utf8_stdout()
    state = dashboard_state()
    print(render_text(state))
    print(f"\nwrote {write_html()}")
