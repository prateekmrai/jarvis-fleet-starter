# Starter repo — build report

Companion "working skeleton" for the guide *How to Build a Multi-Agent AI
System*. It is the runnable version of the guide's clean-room example — a
**content-ops fleet** running the five-stage loop (capture → classify → plan →
build → observe) plus a builder/critic pair, orchestrator, dashboard, watchdog,
memory + recall, notify channel, and the answer-vs-act guardrail.

## Clean-room confirmation
Zero real trading bots, ports, credentials, Supabase, or personal/vault data.
Every module is a fresh example written for the guide. No secrets — a stranger
can clone and run it. The only network code (a real messaging-bot `notify`) is
commented out; the live default just prints.

## Runs offline with no API key?
**Yes.** `model.py` ships a deterministic `fake_model` that serves every model
tier. `python run_demo.py` runs on a fresh clone with **no API key and no
network** and produces `artifacts/weekly-digest.md` (a 3-theme weekly digest)
plus `artifacts/dashboard.html`. Runtime dependencies: **Python 3.12 standard
library only**. The single seam to swap in a real local/hosted model is
`model_call()` / `route()` in `model.py`, documented inline and in the README.

## What was built
- `capture/` — frictionless file inbox, `add_capture()`, `status: raw` frontmatter (collision-proof filenames so a note can never silently vanish).
- `agents/classifier.py` — 4-bucket classifier with the narrow system prompt as a constant; **fails safe to `someday`** on any out-of-set label.
- `agents/planner.py` — note → plan (goal/approach/steps/open-Qs-with-assumed-answers); **kicks thin notes back to someday**; cannot build.
- `agents/builder.py` + `agents/critic.py` — builder drafts; critic reviews adversarially, returns pass/block, **defaults to block** when unsure; review routes to the `strong` tier.
- `orchestrator.py` — plain-script digest job; judges success by the **artifact** (`looks_complete()`), not exit code; escalates via `notify` on failure; save is guardrail-gated.
- `dashboard.py` — reads `status/*.json` heartbeats → text table + static HTML; **stale check** flags silent death.
- `watchdog.py` — **bind-test** liveness (no `SO_REUSEADDR`), **restart-breaker**, **singleton lock**; self-contained demo simulating a dead daemon.
- `memory/` + `recall.py` — plain-markdown note store + dependency-light TF-IDF-ish keyword recall (swap-to-embeddings documented).
- `notify.py` — single `notify(text)` stubbed to print, with commented bot-token wiring.
- `guardrails.py` — answer-vs-act rule; side effects need explicit approval that names the action; gates the irreversible digest save in the demo.
- `model.py` — `route(job)` + `model_call()` seam with `fake_model` default and documented swap points.
- `README.md`, `run_demo.py`, `requirements.txt`, `tests/`, `LICENSE` (MIT), `.gitignore`, root `conftest.py`.

## Test summary
```
python -m pytest -q   ->   29 passed
```
Coverage: classifier routing + fail-safe, planner kickback, critic default-to-block,
orchestrator artifact-check, watchdog breaker/singleton/bind-test, guardrail
blocks-unflagged-action. All offline; side-effecting verbs stay inert in tests
(the orchestrator save raises `ActionBlocked` without explicit approval).

## Quickstart (exact commands)
```bash
cd starter-repo
pip install -r requirements.txt      # only pytest; runtime is stdlib-only
python run_demo.py                   # end-to-end loop, offline -> artifacts/weekly-digest.md
python -m pytest -q                  # 29 passed
```

## Honest limitations
- The `fake_model` is deterministic canned logic, not intelligence — it exists
  so the wiring runs offline. Real judgement only appears after the `model.py`
  swap.
- Recall is lexical (keyword/TF-IDF-ish), not semantic embeddings, to stay
  dependency-free; the swap point is documented.
- The watchdog is a self-contained demo (it simulates a dead daemon and shows
  the breaker/singleton), not a supervisor of real long-running processes.
- Agents run sequentially in one process (via `run_demo.py`); there's no live
  daemon scheduler — this is a teaching skeleton, by design.
