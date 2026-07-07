# The Multi-Agent Fleet Cheat-Sheet

*One page. The whole architecture from the build-along guide, compressed to what you'll actually reference while building. Print it, pin it.*

---

## The five-stage loop

```
  capture ──▶ classify ──▶ plan ──▶ build ──▶ observe ──┐
     ▲                                                   │
     └───────────────────────────────────────────────────┘
```

| Stage | Job | Skip it and… |
|-------|-----|--------------|
| **Capture** | Frictionless inbox for raw input | ideas die in a chat window |
| **Classify** | Sort into narrow buckets | everything's urgent, nothing gets done |
| **Plan** | Goal/approach/steps before building | scope creep; "done" is undefined |
| **Build** | Produce the artifact | (this is the ⅕ everyone starts with) |
| **Observe** | Surface what ran / stuck / failed | you find out it broke a week late |

**Handoff mechanism:** every item carries a `status:` field. Each agent picks up what's tagged for it, does its job, flips the status. That's the whole coordination layer.

---

## The core rules (the ones that actually matter)

**1. Narrow agents, not one smart one.**
Five dumb testable agents beat one brilliant untestable one. Failures localize — you know exactly which agent to look at.

**2. Route by stakes, not by hype.**
High-volume + low-stakes (classify, format, route) → cheap/local model. Low-volume + high-stakes (final review, anything irreversible) → strongest model. One model for everything is the mistake.

**3. Separate the planner from the builder.**
A planner allowed to build will skip planning under pressure. Wire it so it *can't* build.

**4. Build, then a SEPARATE critic tries to reject it.**
Agents can't proofread their own work — same blind spot that made the error hides it. The critic defaults to **block** when unsure. A false pass costs more than a false block.

**5. Judge success by the artifact, never the exit code.**
Exit 0 can mean "produced nothing." Exit nonzero can mean "produced the right file, then a cleanup step errored." Check that the *thing* exists and looks right.

**6. Default to ANSWER, act only on explicit instruction.**
Broad context ≠ broad permission. Drafting is free; anything irreversible needs a distinct "yes, do it" + an approval gate. Eager + irreversible = the failure you don't want unattended.

---

## The always-on layer (resilience)

| Pattern | Do this | Not this |
|---------|---------|----------|
| **Liveness** | Bind-test the port | Connect-test (a zombie still accepts connections) |
| **Restart** | Breaker: stop after N restarts / window → alarm | Restart forever (= restart storm) |
| **Collision** | Singleton lock on startup; exit if already held | Hope two copies never run |
| **Silent death** | Staleness check: last-seen vs max-quiet → red | Wait for it to report an error it can't |

---

## Memory

- **Source of truth = plain markdown notes**, one fact/lesson per file. Portable, diffable, human-readable, backed up by copying a folder. Reach for a database only when files genuinely hurt.
- **Recall = local embeddings** over the notes. Before re-solving, agent asks "have we dealt with this?" Runs locally, costs nothing, low-stakes tier.

---

## Structure

- **Small always-on core** (5–6 agents you can hold in your head) **+ large on-demand specialist library** (research, copy-edit, fact-check…) invoked only when needed, then gone.
- Needed constantly → **core.** Needed occasionally and finishes → **specialist.** When in doubt, specialist.

---

## The five words

- **Agent** — model + narrow job + tools.
- **Daemon** — runs continuously in the background.
- **Subagent** — spawned by an agent for one piece, reports back.
- **Orchestrator** — decides who does what, in what order (often just a script).
- **Watchdog** — checks the others are alive; restarts them.

---

## The 4 bugs that will get you (from the debugging section)

1. **Silent death** → something grew unbounded (a transcript, a log). Cap and prune it; add a staleness check.
2. **Works direct, dies piped** → encoding. Set output to UTF-8 in the entry point.
3. **"Healthy" but hung** → connect-test lied. Bind-test instead.
4. **Fix didn't take** → the running process predates the change. Restart it. *Code change is inert until the process reloads.*

Across all four: **the bug is never where it looks.** Distrust the obvious reading.

---

## How you actually build a 10-agent fleet

You don't. You build a 2-agent fleet, ten times.

> **Never do the task twice.** Do it once by hand. The second time, templatize it into a narrow skill. The third time, an agent does it — not you. Ten agents is what's left over after you've run that loop ten times.

---

*Full build-along guide + working starter repo: [links]. This sheet is the map; the guide is the territory.*
