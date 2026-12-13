# Verify

Verify uses the shared core computation store for pure checks and external probes.
Studio observations retain their signed machine provenance in `verification_runs`.
No workspace command executes in the Worker.

## Public surfaces

The protected HTTP routes and MCP tools call the same implementation:

| MCP tool | HTTP route | Input |
|---|---|---|
| `verify_check` | POST `/v1/verify/check` | UTF-8 `bytes` (or arbitrary `bytes_base64`) and `checks`, or complete Studio `identity` |
| `verify_get` | POST `/v1/verify/get` | Complete `identity` object, identity hash string, or `identity_hash` |
| `verify_list_checks` | GET `/v1/verify/list-checks` | None |
| `verify_deploy_status` | POST `/v1/verify/deploy-status` | `deployment: {provider: "vercel", id: "dpl_..."}` |
| `verify_live_check` | POST `/v1/verify/live-check` | Deployment, `url`, and `expected_text` |

`verification://<identity_hash>` reads the same authorized stored result through
MCP. Pure checks are `json-parse`, `em-dash-scan`, `copy-slot-scan`, and `md5`.
Copy slots mean TODO, TBD, FIXME, lorem ipsum, and double-brace placeholders.
MD5 is an output checksum, never a security identity. SHA-256 identifies bytes.

Pure identity includes bytes, checker name/version, fixed configuration hash
(including source repo), and Worker build plus checker runtime version. Each
returned record contains the identity, run ID, evidence, cache status, and four
separate timestamps. Changing bytes or implementation identity misses. Forced
checks append distinct records. Identity reads never compute missing results.

Studio's registered `fleet-mcp-typecheck` suite uses the working tree (dirty and
nonignored untracked bytes included), lockfile, suite version, runtime (including
installed dependency bytes and extensionless compiler launchers), and
environment hashes. Compiler-resolved sources and inherited configurations are
fingerprinted even when Git ignores them. Symlink and outside-checkout inputs
fail closed. The sidecar refuses a receipt if inputs changed during the
suite. Server reads require `verify:check` and `verify:suite`; the spike's
`verify:read` capability is replaced. Revoked machines cannot supply reusable
results. Timestamp normalization and chronological ordering prevent an older
green from winning over a newer failure with a different timezone offset.
The newest source observation wins even if an older run finishes or arrives later.

## Freshness and gates

`cached`, `validated`, and `strong` follow the PRD freshness contract. Pure byte
checks can recompute expired observations; identity-only validated reads require
bytes. Studio validated/forced reads return `sidecar_rerun_required` rather than
pretend the Worker ran the suite. A heartbeat does not refresh suite evidence.
Explicitly allowed stale suite results carry `cache_status: stale` and cannot
pass a gate. `gating: true` rejects stale results even with `allow_stale: true`.

Deploy and live probes currently support Vercel's immutable deployment IDs.
Deploy status verifies the provider response ID. Optional Worker secret
`VERIFY_VERCEL_TOKEN` authenticates the provider request. A deployment alias is
never an identity. Live checks require the matching `x-fleet-deployment-id` or
`x-deployment-id` response header. Missing or mismatched markers return
`freshness_unmet`, including when page text would pass.

External gates default to `gating: true`, always observe, and never fall back to
cached green. Explicit `gating: false` permits bounded cached observations but
always returns `gate_passed: false`. Status observations use the PRD design TTLs
of 30 seconds (300 seconds for provider ERROR); live observations use 60 seconds.
Caller freshness can tighten these bounds. Network failures are explicit errors.
Redirects, response bodies, and total observation time are bounded.

## Target grants

The control plane provisions exact `verify_target_grants` rows, scoped by tenant,
namespace, token, allowed personal source repo, provider, deployment ID and URL.
The empty URL grants provider status; a canonical HTTPS URL grants that live
page. Every redirect target requires its own grant. Cache reads recheck current
grants. Missing grants deny access, including known result hashes. Capabilities
`verify:deploy` and `verify:live` are separate from `verify:check`.

## Reproduction and evidence

Run `npm ci`, `npm test`, `npm run typecheck`, and `npm run build`.
The build command is a dry run. `tests/verification-surface.test.ts` exercises
protected HTTP routes and a negotiated MCP session over the real handler using
SQLite-backed D1. The [workerd receipt](evidence/verify-23-workerd.json) records
actual HTTP calls to the local Cloudflare Worker runtime: supplied-byte success,
cache reuse, changed-byte failure, binary checks and a distinct forced run.
The [Studio receipt](evidence/verify-23-studio.json) records the actual registered
suite, its signed local ingestion, matching stored run, changed-lockfile miss,
and explicit forced-rerun request. `tests/verification-adversarial.test.ts` preserves the failing
offset-timestamp scenario and tied-rerun ordering. Pure and deployment test files
cover identity changes, forced history, freshness, grant revocation, wrong deploy
markers, redirects, changed page text and offline observations.

This lane does not deploy. The trusted runner owns publication, then independent
verification of the new revision on the deployed surface. Before this change,
production `/version` reported `2ac29132e0ef9e45f4d67e1f96f6919eb9e03b99` during
the third recovery attempt (2026-12-13 UTC). This observation does not verify the new code.

For a repeatable signed Studio check against local workerd, apply local migrations,
then start `npm run dev -- --local --port 18750 --inspector-port 19750 --var
TOKEN_HMAC_KEY:verify-local-key --var BUILD_SHA:verify-23-local`. In another shell,
run `TMPDIR=/tmp NODE_DISABLE_COMPILE_CACHE=1 NPM_CONFIG_CACHE=/tmp/fleet-23-npm-cache node scripts/verify-local-surface.mjs`. Keep all temporary directories and npm cache outside the checkout and stop concurrent writers during capture.
It provisions local synthetic credentials, executes the registered suite, ingests
its signed receipt, and proves exact-run lookup, dependency miss and rerun behavior.
The local capture explicitly allows a 3,600-second suite observation age (a capture threshold) and sends a signed heartbeat after the suite, without refreshing its observation time. It preserves the raw suite receipt before ingestion.
It writes `/tmp/fleet-23-studio-receipt.json` and refuses non-localhost targets.

Optional local shadow: the copied-tree enqueue failed with `shutil.Error` because
confined HOME resolved inside the checkout and its queue recursively copied
itself (`ad7532e0688726f28dc3`). The generated tree was removed. This failed optional experiment was not retried. No model result
was used or graded. The isolated test had failed on the original code with
`true !== false`, then passed after the chronological-order fix.

The recovery attempt queued a separate pre-edit compiler-input comparison,
`cfa46f890fa0c9e67968`, under `/tmp/fleet-23-local-shadow/local-shadows/queue/`.
Its isolated dependency test failed before the compiler-input implementation.
The shadow is optional and carries no completion credit without independent review.

## Render

Render lives inside Verify: one `RenderHub` Durable Object per tenant and
namespace, no standalone service. Routes: `POST /v1/render/jobs` (enqueue),
`GET /v1/render/jobs/<id>` and `/screenshot`, `POST /v1/render/jobs/<id>/cancel`
(`cancelled`, `already_complete`, or `not_found`), `GET /v1/render/usage`.
The capability is `verify:render`. Only the synthetic fixture page renders.

- **States:** queued, running, complete, failed, cancelled. An alarm owns
  execution after the enqueue response. A running job found after an object
  restart is failed as `interrupted_data_loss`. A cancelled render is never
  indexed or cached as a result.
- **Render identity (PRD 7.5.7, always-observe):** requested and final URL,
  viewport, state profile id and version (locale, theme), renderer version,
  browser version as reported by the browser, readiness rule and timeout,
  normalization version, `full_page`. Every call renders. The hash is over the
  normalized PNG (animations, transitions, carets frozen); the raw PNG is kept
  as evidence. A match with the latest render for the same principal and identity
  returns `cache_status: hit`, `stored_render_id`, and a fresh
  `last_validated_at`; a changed page stores a new render. A readiness timeout
  is `ready: false` and fails the job.
- **Warm pool:** one browser per principal (max 2 warm), least recently used
  evicted, fresh isolated context per job, all closed when idle.
- **Quotas (design decisions):** 4 active jobs per principal, 8 per namespace,
  200 enqueued renders and 1,800,000 browser ms per principal per UTC day.
- **Cost:** measured browser ms per job and per principal per day, with an
  estimate at an assumed USD 0.09 per browser hour (an assumption to reconcile
  against billing, not a billed amount). Reported by `/v1/render/usage` and per job.
