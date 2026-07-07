"""
model.py — the model seam. THIS is the one place you swap in a real model.

The guide's section 3 lesson: don't use one model for everything. Route by
STAKES. `route(job)` maps a job name to a tier; `model_call(...)` sends the
prompt to whatever backs that tier.

By default this repo is fully offline: every tier is served by `fake_model`,
a deterministic canned-response function with ZERO dependencies and ZERO
network. That means `python run_demo.py` runs on a fresh clone with no API key.

    ┌─────────────────────────── THE SWAP ───────────────────────────┐
    │  To use a real model, edit `model_call` below. Replace the      │
    │  `fake_model(...)` line with a call to your provider, e.g.:      │
    │                                                                 │
    │    # local model (cheap tier):                                  │
    │    #   import ollama                                            │
    │    #   return ollama.chat(model=model, messages=[...]) ...      │
    │                                                                 │
    │    # hosted model (strong tier):                                │
    │    #   from anthropic import Anthropic                          │
    │    #   client = Anthropic()   # reads ANTHROPIC_API_KEY         │
    │    #   msg = client.messages.create(model=model, system=system, │
    │    #       max_tokens=1024, messages=[{"role":"user",...}])     │
    │    #   return msg.content[0].text                               │
    │                                                                 │
    │  The rest of the fleet never changes — it only ever calls        │
    │  model_call()/route(). That's the whole point of a seam.         │
    └─────────────────────────────────────────────────────────────────┘
"""
from __future__ import annotations

# --- The router (guide §3: "route by stakes, not by hype") -------------------
# Map each job to a tier. High-volume/low-stakes -> cheap (ideally a local
# model that costs nothing). Low-volume/high-stakes -> strong. Irreversible
# work should always go to the top tier.
_JOB_TIERS = {
    "classify": "cheap",   # runs constantly, a wrong bucket is cheap to fix
    "recall": "cheap",     # local embeddings-ish; high volume
    "plan": "mid",         # some judgement, but recoverable
    "build": "mid",        # drafting; the critic is the real gate
    "review": "strong",    # the LAST line of defense before anything ships
}

# What actually backs each tier. With no key, all three point at the mock.
# When you do the swap above, you might set:
#   "cheap": "llama3.2:3b" (local), "strong": "claude-…" (hosted), etc.
_TIER_MODELS = {
    "cheap": "fake:cheap",
    "mid": "fake:mid",
    "strong": "fake:strong",
}


def route(job: str) -> str:
    """Return the model id for a job. Unknown jobs fail safe to the cheap tier."""
    tier = _JOB_TIERS.get(job, "cheap")
    return _TIER_MODELS.get(tier, "fake:cheap")


def model_call(system: str, user: str, model: str | None = None) -> str:
    """The single call site the whole fleet uses. Swap the body to go live.

    `system` is the agent's narrow prompt (the program). `user` is the input.
    `model` is a tier id from route(). Returns the model's text response.
    """
    model = model or route("classify")
    # >>> SWAP POINT <<< replace this line with a real provider call.
    return fake_model(system=system, user=user, model=model)


# --- The mock model ----------------------------------------------------------
# Deterministic, offline, dependency-free. It reads the agent's system prompt to
# figure out which role is calling, then returns a canned-but-sensible answer so
# the whole loop actually produces a digest without a network. It is NOT smart;
# it just has to be predictable enough to demo the wiring.

def fake_model(system: str, user: str, model: str = "fake:cheap") -> str:
    role = _detect_role(system)
    if role == "classifier":
        return _fake_classify(user)
    if role == "planner":
        return _fake_plan(user)
    if role == "builder":
        return _fake_build(user)
    if role == "critic":
        return _fake_critic(user)
    # Unknown role: echo nothing meaningful. Callers have their own fail-safes.
    return ""


def _detect_role(system: str) -> str:
    s = system.lower()
    if "you are a classifier" in s:
        return "classifier"
    if "you are a planner" in s:
        return "planner"
    if "you are a critic" in s:
        return "critic"
    if "you are a writer" in s or "you are a builder" in s:
        return "builder"
    return "unknown"


def _fake_classify(note: str) -> str:
    """Cheap keyword triage standing in for a small local classifier."""
    text = note.strip().lower()
    words = text.split()
    # Very short fragment with no verb-y content -> noise (guide's edge case).
    if len(words) <= 2:
        return "noise"
    if "?" in note or any(k in text for k in ("research", "look into", "investigate", "how does", "why does")):
        return "research"
    if any(k in text for k in ("draft", "write up", "publish", "digest", "post about")):
        return "draft"
    return "someday"


def _fake_plan(note: str) -> str:
    """Return a structured plan, or the TOO_THIN sentinel for a threadbare note."""
    body = note
    # If the note the planner was handed is basically empty, refuse to plan.
    if len(body.split()) < 4:
        return "TOO_THIN"
    return (
        "Goal: produce a short, publishable weekly digest of this week's saved items.\n\n"
        "Approach: gather the week's items, cluster by theme, summarise each cluster "
        "in 2-3 sentences, then top-and-tail with an intro and a one-line signoff.\n\n"
        "Steps:\n"
        "1. Gather this week's saved items.\n"
        "2. Cluster into 3-5 themes.\n"
        "3. Draft each theme block.\n"
        "4. Assemble + intro + signoff.\n\n"
        "Open questions:\n"
        "- Fixed length or variable? (assume ~400 words unless told otherwise)\n"
        "- Links inline or as a footer list? (assume footer)"
    )


def _fake_build(payload: str) -> str:
    """Draft the digest. Deterministically derives one theme block per SOURCE
    item so the critic has something real to check against (no invented counts).

    We parse ONLY the SOURCE section — not the plan's bullet points — so the
    stated count reflects the actual inputs.
    """
    source = payload.split("SOURCE:", 1)[1] if "SOURCE:" in payload else payload
    items = [ln[2:].strip() for ln in source.splitlines() if ln.startswith("- ")]
    if not items:
        items = ["a saved item"]
    blocks = []
    for i, item in enumerate(items, 1):
        blocks.append(f"**Theme {i}.** {item} — worth a closer look this week.")
    body = "\n\n".join(blocks)
    return (
        "# Weekly Digest\n\n"
        "Here's what stood out from this week's saved items.\n\n"
        f"{body}\n\n"
        f"That's {len(items)} threads worth your time. — the content-ops fleet\n"
    )


def _fake_critic(payload: str) -> str:
    """Adversarial check. Verifies the draft's *claimed* thread count against the
    number of theme blocks actually present — the guide's worked example, where
    the critic catches a builder that 'rounds a vibe into a number'.
    """
    import re

    draft = payload.split("DRAFT:", 1)[1] if "DRAFT:" in payload else payload
    if "# Weekly Digest" not in draft:
        return "block — draft is missing the digest header the plan called for."
    theme_blocks = draft.count("**Theme")
    claimed = re.search(r"That's (\d+) threads", draft)
    if claimed and theme_blocks and int(claimed.group(1)) != theme_blocks:
        # A drifted draft (claiming more than it delivered) is blocked here.
        return (
            f"block — draft claims {claimed.group(1)} threads but only "
            f"{theme_blocks} are present. Unsupported count."
        )
    return "pass"
