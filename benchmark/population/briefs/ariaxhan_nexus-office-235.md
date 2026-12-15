## Goal

Reduce actual Opus/Sol work by having a strong model **decompose substantial coding work once**, then delegate tiny, independently verifiable code changes to local models.

The local model is a cheap coding worker, not Nexus's planner or control plane.

Target:

`frontier decomposition → tiny patch contracts → local workers → deterministic verification → frontier only for escalation/integration`

## Why

The #187/#199 investigations established that asking small models broad questions such as "is this issue actionable?" is the wrong abstraction. That work remains historical evidence; do not redo it here.

The useful hypothesis is much narrower:

> A local model does not need to understand Nexus. It may only need to change 5–30 lines in one file under an explicit contract and pass a real test.

This issue tests and, if supported, ships that.

## Micro-patch contract

A local task must contain:

- one exact objective;
- only the relevant file/snippet/context;
- explicit allowed file(s);
- small expected diff/scope bound;
- explicit acceptance test/check;
- prohibited external side effects;
- no architecture/product judgment;
- deterministic validation of scope and result.

Examples:

- change a conditional;
- add a small pure function;
- add an error case;
- wire an existing function;
- add/update a focused test;
- add a schema/serialization field;
- small known-mechanism bug fix;
- bounded logging/instrumentation;
- repetitive small refactor.

Do not delegate architecture, ambiguous debugging, broad cross-repo work, deployment, auth/payment actions, or tasks without a meaningful verifier.

## Worker lifecycle

Prefer **stateless patch workers** over persistent worktrees:

`contract + relevant source → local model → unified diff/patch → Nexus applies in controlled workspace → tests`

Do not create one persistent git worktree per microtask.

If a temporary checkout/worktree is genuinely required, it must be owned and automatically removed on success, failure, timeout, cancellation and escalation. Crash/restart reconciliation must reclaim abandoned worker state. Preserve only explicit recovery evidence/patches.

Hard invariant: **zero leaked microtask workspaces after terminal completion or reconciliation.**

Do not duplicate large dependency/model/build caches per worker when safe shared caches suffice.

## Phase 1 — historical benchmark

Use real landed Nexus changes. Reconstruct a meaningful sample of independently reproducible small patches from their pre-change revisions.

For each case:

1. hide the historical patch;
2. give the local worker the original bounded requirement and relevant source only;
3. have it return a patch;
4. mechanically enforce allowed paths/scope;
5. apply in isolation;
6. run the historical/focused acceptance test;
7. on failure, return the test failure for **one** bounded repair attempt;
8. score against verified outcome, not textual similarity to the historical diff.

Benchmark installed local coding-capable models appropriate for this Mac. Do not assume qwen2.5:7b represents the tier; test practical current 3–8B candidates where available.

Measure by task shape:

- files touched;
- diff size;
- task type;
- whether a strong explicit test exists;
- first-pass success;
- success after one repair;
- latency;
- out-of-scope edits;
- escalation rate;
- temporary disk bytes created and bytes remaining after cleanup.

Derive the safe delegation boundary from Nexus's own data.

## Phase 2 — dogfood on real Nexus work

Only if Phase 1 shows a useful safe region:

1. have the frontier worker decompose a real issue into explicit micro-patch contracts;
2. route purely mechanical contracts to deterministic code;
3. route only historically supported tiny coding contracts to local workers;
4. verify every patch mechanically;
5. allow one local repair from test feedback;
6. escalate only the failed/ambiguous **subtask**, not the whole parent issue;
7. integrate and run the parent issue's normal verification.

The frontier model should return for decomposition, unresolved reasoning, integration conflicts, or failed local work. It should not personally type every five-line change.

## Acceptance

This issue is done only when all of these hold:

1. a reproducible historical micro-patch benchmark exists using real Nexus changes;
2. at least one local model demonstrates a clearly bounded safe/useful task region, **or** the benchmark falsifies the hypothesis and records that negative result;
3. if a safe region exists, at least one real Nexus task is decomposed and completed through local micro-patch workers;
4. local success is established by tests/checks, never by the model claiming success;
5. one failed local patch demonstrates bounded repair → escalation without losing the parent task;
6. no local worker can modify files outside its contract;
7. forced cancellation/crash proves temporary worker state is reclaimed;
8. leaked worker workspaces after reconciliation: **zero**;
9. before/after is reported for:
   - frontier coding/tool turns;
   - frontier tokens/cost;
   - local worker success and escalation rate;
   - total time to verified integrated outcome;
   - peak and residual temporary disk usage.

## Non-goals

- no new general orchestration framework;
- no broad ACT/HOLD or "does work exist?" local classifier;
- no generic context summarizer;
- no retrieval redesign in this issue;
- no attempt to replace Opus/Sol wholesale;
- no local-model delegation merely to increase a local-model percentage.

Retrieval/context findings stay with #199/#187 as prior evidence.

## Priority

Optimize for:

> **verified useful code shipped per frontier token and minute**

The intended end state is simple: strong models decide/decompose hard work; deterministic code and cheap local models do the tiny mechanical coding; tests decide whether those patches are accepted.