# Content-ops fleet — starter repo

The **working skeleton** for the guide *"How to Build a Multi-Agent AI System."*
It's a tiny, runnable fleet of narrow AI agents that capture ideas, decide what
they are, plan them, draft content, and review their own drafts before anything
ships — coordinated by a plain-script orchestrator, watched by a dashboard and a
watchdog, backed by plain-text memory.

> **This is a teaching skeleton, not a finished product.** Every module is
> deliberately small and heavily commented so you can read the *why*, not just
> the *what*. It's the streets, not the whole city — lay them down once and every
> future agent has somewhere to plug in. Swap the mock model for a real one and
> harden the pieces you actually depend on.

It runs **fully offline, with no API key and no network**, because a mock model
(`model.py`) serves every call by default. Clone it and watch the loop work in
one command.

---

## The five-stage loop

Everything here runs through the same shape (it's a loop — "observe" feeds the
next "capture"):

```
capture  ->  classify  ->  plan  ->  build  ->  observe
  |            |            |         |           |
 inbox/     classifier   planner   builder +   dashboard +
 (raw       (4 buckets,  (goal/    critic      heartbeats
  notes)     fail-safe)   steps/   (adversarial
                          kickback) review, defaults to block)
```

Only *build* is the part most tutorials teach. The other four are the difference
between a demo and a system.

## Quickstart

```bash
# (optional) create a virtualenv, then:
pip install -r requirements.txt      # only pytest; runtime is stdlib-only

python run_demo.py                   # the whole loop, end to end, offline
python -m pytest -q                  # the test suite (all offline)
```

`python run_demo.py` drops a few example captures into `inbox/`, runs
classify → plan → build → critic → orchestrator, prints what each stage did, and
writes a real artifact: **`artifacts/weekly-digest.md`** (plus a static
`artifacts/dashboard.html`). It also demos the guardrail, memory + recall,
notifications, and the watchdog's restart-breaker + singleton lock.

## What's in here

| File / dir            | Guide § | What it is |
|-----------------------|---------|------------|
| `capture/`            | §4      | Frictionless file inbox; `add_capture()` drops a `status: raw` note |
| `agents/classifier.py`| §5      | Labels a note research/draft/someday/noise; **fails safe to someday** |
| `agents/planner.py`   | §6      | Note → plan (goal/approach/steps/open-Qs); kicks thin notes back; **can't build** |
| `agents/builder.py`   | §7      | Drafts the artifact from a plan |
| `agents/critic.py`    | §7      | Reviews adversarially; pass/block; **defaults to block**; routes to the strong tier |
| `orchestrator.py`     | §8      | Runs the digest job as a plain script; judges success by the **artifact**, not exit code |
| `dashboard.py`        | §9      | Reads `status/*.json` heartbeats → table/HTML; **stale check** catches silent death |
| `watchdog.py`         | §10     | **Bind-test** liveness, **restart-breaker**, **singleton lock** (self-contained demo) |
| `memory/` + `recall.py`| §11    | Plain-markdown note store + dependency-light keyword recall |
| `notify.py`           | §13     | One `notify(text)` function (stubbed to print) |
| `guardrails.py`       | §14     | Answer-vs-act: side effects need an explicit, action-naming go-ahead |
| `model.py`            | §3      | `route(job)` + `model_call()` seam; `fake_model` default |

## Swapping in a real model

The entire fleet only ever calls `model_call()` and `route()` from `model.py`.
That's the one seam. To go live:

1. Open `model.py`. Point the tiers in `_TIER_MODELS` at real models (e.g. a
   local `llama` for the `cheap` tier, a hosted model for `strong`).
2. Replace the `fake_model(...)` line inside `model_call()` with a call to your
   provider's SDK (there's a commented example in the file).
3. Add the SDK to `requirements.txt`.

Nothing else in the repo changes — that's the point of a seam. The routing
principle (route by *stakes*, not hype: cheap/local for high-volume low-stakes,
strong for rare high-stakes review) is baked into `route()`.

## Design notes worth internalizing

- **The prompt is the program.** Each agent's narrow system prompt is a
  constant at the top of its file. Read them.
- **Every agent fails safe.** Garbage from the model never crashes the fleet or
  loses data — classifier → `someday`, critic → `block`, planner → kickback.
- **Plain text on disk everywhere.** You can `cat` any note, heartbeat, or
  memory file to debug. Reach for a database only when files genuinely hurt.
- **Side effects are gated.** The demo shows an irreversible save blocked until
  it's explicitly approved and named. In tests those verbs stay inert.

## Layout

```
starter-repo/
  run_demo.py         # one-command end-to-end demo
  model.py            # the model seam (fake_model default)
  common.py           # tiny shared plumbing (frontmatter, heartbeats, paths)
  guardrails.py  notify.py  recall.py  dashboard.py  watchdog.py  orchestrator.py
  capture/            # the inbox + add_capture()
  agents/             # classifier, planner, builder, critic
  memory/             # plain-markdown note store
  tests/              # offline pytest suite
  inbox/ status/ artifacts/ memory/notes/   # created at runtime (plain files)
```

MIT licensed. Built to be copied.
