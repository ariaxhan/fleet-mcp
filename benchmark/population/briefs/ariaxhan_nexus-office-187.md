## Timing

**Deferred until the current Office stability work is complete.** Research and benchmark only. Do not start implementation during stabilization.

## Goal

Test whether Nexus can make routine decisions faster and cheaper without losing correctness. Principle: **minimum ceremony necessary for confidence.**

## Benchmark

- Use the same historical Nexus decisions with known outcomes to compare **Jev**, small local models, and the current Claude/Codex path. Keep the examples and scoring consistent across candidates.
- Cover needs-human classification; urgency; provider/worker routing; retry/fallback; routine versus exceptional work; feed-worthiness; and required verification level.
- Measure correctness and correction rate; p50/p95/p99 decision latency; cost; whether confidence is calibrated and useful for escalation; and failure behavior.
- Measure existing coordination overhead separately: input → noticed → work starts → useful output → verified done, and failure → detection → recovery. Report where time is actually spent before proposing a faster decision plane.
- Investigate an escalation hierarchy: **deterministic procedure → local decision model → fast remote decision model → frontier reasoning → human**. Define when each step should escalate rather than assuming every decision needs a model.

## Deliverable

A reproducible benchmark harness/dataset description, results with uncertainty and failure cases, and a recommendation on whether any tier merits a later experiment. Instrument and benchmark before optimizing.

## Out of scope

- No model training yet.
- No Jev production integration or required Jev dependency.
- No changes to current coordinator behavior.
