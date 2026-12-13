# Control plane, issue 26

The control plane uses the existing Worker, D1 token registry, namespace policy revision, idempotency store, change feed and recovery outbox. G0 and G1 review 2 passed before this build. Shared core issue 17 is closed and present in this checkout. The prior attempt completed implementation at c0a0a2484980a99b73c81e0617127809b3ee0f95 but trusted publication encountered conflicts in core.ts and handler.ts. This attempt recovered that commit, preserved newer Fleet notifications, Brief routes and Exemplar routes, and reran verification on the merged tree. No separate checkpoint file was present in the prior attempt artifacts.

## Operations

| Surface | Required grants | Behavior |
|---|---|---|
| `POST /admin/tokens/issue` | `admin`, `auth:manage` | Random public ID and 256-bit secret, HMAC verifier only in D1; default expiry 90 days, bounded by issuer expiry |
| `GET /admin/tokens/get?token_id=...` | Same | Namespace-scoped metadata, never verifier or secret |
| `POST /admin/tokens/rotate` | Same | Distinct successor; overlap from zero to 24 hours, never extending predecessor expiry |
| `POST /admin/tokens/revoke` | Same | Immediate authoritative revocation and policy revision bump |
| `POST /admin/allowlist/add`, `remove`; `GET /admin/allowlist/list` | Same | Explicit resource IDs, constrained delegation ceiling, actor and fixed audit reason metadata |
| `POST /admin/sync/run?target=github` | `admin`, `connector:github`, `issue:read` | Existing issue and PR reconciliation, coverage advances only after complete upstream fetch |
| `POST /admin/sync/run?target=agentdb` | `admin`, `connector:sync`, `recall:sync` | Existing observed snapshot sync; without a snapshot returns existing coverage without advancing it |
| `GET /admin/sync/coverage?target=github` or `agentdb` | Same target grants | Scoped coverage and original upstream observation/cursor |
| `GET /admin/audit?after=0&limit=50` | `admin`, `audit:read` | Sanitized metadata only, namespace-filtered bounded pagination |

Every mutation requires `idempotency_key`. Token mutations require an enumerated `reason`: `issue`, `rotation`, `compromise`, `retired`, or `access_removed`. Allowlist changes require `reason_code`; unfamiliar codes become `unspecified_reason` in audit. Reusing a key with a different request fails. A token issuance retry returns metadata and `secret_available: false`, because retaining plaintext for replay would violate the once-only disclosure contract.

The thin client is `node scripts/fleetctl.mjs <https-origin> <token|allowlist|sync|audit> <action> '<JSON>'`, using `FLEET_ADMIN_TOKEN` from the caller's secret store. Keep issuance stdout in that secret store. The old direct-D1 issue-token writer is retired. The two spike sync routes are replaced by `/admin/sync/run`; both repository callers were migrated.

## Policy and audit

All 17 classes enumerated in `src/allowlist-admin.ts` are manageable: repos, documents, exemplars, source paths, lesson collections, source DBs, uploads, artifacts, checkpoints, sessions, URLs, deployments, deployment projects, resources, browser profiles, benchmark runs and fixture manifests. New principals start with an explicit empty policy. Removing an entry affects historical and cached reads as well as current reads. Constraint values require observed matching metadata; unavailable metadata fails closed.

Migration 0018 seeds existing namespace admins' delegation ceilings with explicit current personal resource IDs. It does not add wildcards or grants for clients. Adding a genuinely new resource to that ceiling requires a reviewed seed migration. Existing unmanaged principals keep their pre-existing access until managed, avoiding an unreviewed production-wide access cutover. This compatibility boundary is not a claim that the whole R3 client-isolation contract has independent certification.

Token and policy batches assert live actor authority before committing. Rotation also asserts a live predecessor, and issuance binds the policy revision. A stale grant or revocation aborts the whole transaction. Protected routes recheck authentication before returning a payload. Expiry is enforced on every authentication and persisted by the scheduled sweep.

Audit sanitizer version 1 rebuilds entries from per-operation typed schemas before persistence, completion recovery and reads. Unknown operations and errors become fixed enums. Bodies, queries, prompts, headers, cookies, nested extras, secret-shaped identifiers and unapproved digests are dropped without hashing. Correlation headers are sanitized before metrics too. Token secrets never enter receipts or audit. Control-plane events remain in the internal ordered feed but are excluded from public context-feed pagination, so a read token cannot discover token IDs. Mutation audit rows retain actor, target ID, reason code and changed filter class where applicable. Audit failure before dispatch denies the operation; completion failure alerts and queues a sanitized recovery row. Recovery replay is conditional inside its transaction, so overlapping cron calls cannot duplicate a completion. Summary membership tracks each row once, including late recovered entries, and appends immutable daily summary versions. Daily metadata summaries survive raw retention; benchmark-pinned rows survive the 180-day pruning rule.

## Verification

Run from the repository root:

```sh
npm ci
npm test
npm run typecheck
npm run build
node scripts/control-plane-proof.mjs /tmp/fleet-control-plane-http.json
```

The HTTP proof starts an isolated local Cloudflare workerd process with real local D1, R2 and KV bindings. It publishes this repo's PRD as a personal document, then exercises issuance, lookup, once-only replay, all allowlist classes, resource removal, historical denial, rotation, revocation, sync coverage and sanitized audit reads. It records only fixed checks and source identity, then stops its server and removes the temporary state. It is functional verification, not a benchmark arm.

Evidence is in `evidence/`: `tests.log`, `audit-tests.log`, `http.json`, `build.log` and `typecheck.log` identify this attempt's checks. Log snapshots normalize terminal colors and trailing whitespace. The HTTP receipt includes a SHA-256 of the source and migrations; its Git SHA is the baseline checkout, since the test exercises the working tree before this commit. A prior full-suite timing failure is retained as `render-timing-failure.log`: under concurrent local-runtime startup a cleanup deadline overwrote the primary render deadline with `context_cleanup_failed`. Cleanup now retains the deadline reason when its own budget expires; the existing regression covers that distinction. A later saturated-host run timed out six existing render tests; its transcript is `host-load-timeouts.log`. A serial run also encountered a host timeout, retained in `serial-host-timeout.log`; the final complete run uses the repository command `npm test`. The first HTTP run overlapped an audit migration edit and returned `audit_unavailable`; it was discarded as a completion receipt and rerun from fresh isolated state.

The read-only production baseline returned the deployed build recorded in `production-baseline.json`. Python's default user agent initially received HTTP 403; the repository probe user agent returned HTTP 200 on both production origins. This lane did not push, deploy or close the issue. Production acceptance of this revision belongs to the trusted runner after landing, including installing the updated sync script and issuing its target-specific connector grants before retiring its old route. No efficacy claim, treatment run, preregistration freeze or publication occurred. Full deployed R3 security certification remains a separate independent G2 check.

Optional local shadow comparison was ineligible for this integration recovery: the existing failure was a Git publication conflict, with no failing isolated credential-free acceptance command before editing. No local-model output was applied or graded.

## Publication conflict recovery, 2026-12-12

The recovered implementation is based on main 88a1bd4. Integration preserves Fleet event notifications, Brief operations and Exemplar routes. Reference listings, historical reads, cached deltas and change feeds now enforce the current resource and source-path policy. The sanitizer recognizes the current route inventory.

The merged tree passed all 162 tests plus forward migrations (`evidence/recovery-tests.log`), type checking (`evidence/recovery-typecheck.log`) and the dry-run build (`evidence/recovery-build.log`). Read-only production health checks returned HTTP 200 on both configured origins (`evidence/recovery-production-baseline.json`). Those health checks establish availability only, not deployment of this revision. All 52 local HTTP acceptance checks passed (`evidence/recovery-http.json`), using real local D1, R2 and KV bindings. The trusted runner owns publication, deployment and independent verification; this lane did not push, deploy or close the issue.
