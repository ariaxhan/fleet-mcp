# Shared core acceptance, issue 17

Date: 2026-12-11. Personal-project corpus only (ariaxhan/fleet-mcp files and git history). Gate G1 verdict
checked on its surface: [g1-verdict-r2.md](../gates/g1-verdict-r2.md) is GO (review 2, commit 384814b); no work here depends
on explicit Codex remote cancellation.

This rebuild replaces an earlier implementation commit (84101d4) that was lost with its attempt checkout (its absence is recorded in the Nov to Dec attempt logs, and per AGENTS.md a missing artifact is a data-loss failure, not reconstructed evidence); its test and evidence claims are not reused. Everything below was
re-run in this attempt.

## Matrix (core rows)

Status key: LOCAL = green in the repository test suite against real repository files and git history; DEPLOYED =
UNPROVEN until the trusted runner lands, deploys and runs the probe with a real token (this lane has no FLEET_CORE_TOKEN).

| Row | Component | Authorized real-data source | Test | Local | Deployed |
|---|---|---|---|---|---|
| Content-addressed store | src/core.ts (R2 body by SHA-256, integrity check on serve) | AGENTS.md, PRD.md, docs/execution-plan.md, README.md, src/core.ts at HEAD | tests/core-personal-data.test.ts, tests/core.test.ts (corrupt copy never served) | LOCAL | UNPROVEN |
| Version registry and tombstones | versions, resources, docHistory, deleteDoc | real PRD.md revision pair from git history | tests/core-recovery.test.ts (tombstone), core-personal-data | LOCAL | UNPROVEN |
| Change feed, transactional append | one D1 batch: version, pointer, event, outbox, idempotency | same | tests/core.test.ts, core-recovery (cursor_expired) | LOCAL | UNPROVEN |
| Recoverable outbox | applyOutbox, recoverOutbox, retry with backoff, no starvation | same | core-recovery (crash between commit and delivery) | LOCAL | UNPROVEN |
| Cache per-class TTLs | src/cache.ts CACHE_TTL_S (PRD 4.5 values) | synthetic cache keys (no corpus needed) | tests/cache.test.ts | LOCAL | n/a |
| Invalidation per R2 | copyInvalidate, outbox eviction of delta copies, KV wipe loses no history | same | cache.test.ts, core.test.ts, core-recovery | LOCAL | UNPROVEN |
| Complete identities, forced rerun distinct | identityHash, storeResult force | synthetic identities | cache.test.ts | LOCAL | n/a |
| Single-flight and fencing | acquireLease, assertFence in D1 | synthetic | cache.test.ts | LOCAL | n/a |
| Delta engine | src/delta.ts, since_version on docs/get | real PRD.md old and new revisions | tests/delta.test.ts, core-personal-data, core-recovery | LOCAL | UNPROVEN |
| Auth and audit | src/auth.ts, audit before dispatch, completion recovery outbox | n/a | core.test.ts, core-recovery (audit down before and after effect) | LOCAL | UNPROVEN |
| Idempotency store | (token, tool, key) with request hash, 30 day retention | n/a | core.test.ts, core-recovery | LOCAL | UNPROVEN |
| Optimistic concurrency | expected_version, racing writers | n/a | core-recovery | LOCAL | UNPROVEN |
| Personal-project boundary | PERSONAL_SOURCE_REPOS allowlist | synthetic excluded identifier | core-personal-data | LOCAL | UNPROVEN |

## Not covered by this job

Tools of other areas (issues, recall, fleet, verification, render, sidecar) keep their own matrix rows under #19 to #26. The
HandoffCoordinator Durable Object stays: it belongs to the handoff area and is not superseded by the core. Migration 0002
stays immutable because it is already applied in staging and production; 0012 expands it.

## Deployed verification (pending, UNPROVEN)

After the trusted runner lands and deploys, run `scripts/core-acceptance.mjs` against staging and production with a
read token, then fill the Deployed column. Absent a token the script exits 2 and writes no evidence.
