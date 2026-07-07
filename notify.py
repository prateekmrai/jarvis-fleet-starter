"""
notify.py — the fleet's one outbound voice (guide §13).

Anything that needs your attention calls notify(): the critic blocks something,
a watchdog breaker trips, the digest is ready. The pattern is identical across
every messaging platform — a bot token, a send-message endpoint, one function
everything routes through. Here it just prints, so the repo has no secrets and
needs no network.
"""
from __future__ import annotations

# Collect messages in-process too, so the demo/tests can assert on them without
# capturing stdout. A real deployment wouldn't need this list.
_SENT: list[str] = []


def notify(text: str) -> str:
    """Send `text` to you. Stubbed to print + record. Swap the body to go live."""
    _SENT.append(text)
    print(f"[notify] {text}")

    # --- To wire a real messaging bot, replace the print above with something
    # --- like this (kept commented so the repo stays offline and secret-free):
    #
    #   import os, urllib.request, urllib.parse, json
    #   token = os.environ["BOT_TOKEN"]          # never hardcode a token
    #   chat_id = os.environ["CHAT_ID"]
    #   url = f"https://api.messaging-platform/bot{token}/sendMessage"
    #   data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode()
    #   urllib.request.urlopen(url, data=data, timeout=10)
    #
    # Gotcha (guide §13): if 'send' fails only for this service with an opaque
    # TLS error, suspect the certificate chain — point at the OS cert store.
    return text


def sent_messages() -> list[str]:
    """Return everything notify() has emitted this run (for demo/tests)."""
    return list(_SENT)
