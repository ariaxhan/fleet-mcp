# Scaffold deployment

G0 is GO: [owner sign-off](gates/g0-signoff.md), committed at eab8f3c.
The earlier #1 attempt correctly stopped before that sign-off. This scaffold is
infrastructure for the spike, not a G1 verdict or an implemented MCP server.
No benchmark is run, preregistered or published by these commands.

## Fresh checkout

Prerequisites: Node 22 or newer, npm, Python 3, Git, and an authorized Cloudflare
API token for this account's Workers, D1, KV, R2 and Browser Rendering bindings.
Use the canonical checkout on main. Bindings in wrangler.toml are the provisioned
personal-project staging and production resources. No other corpus is connected.

```sh
npm ci
npm test
npm run typecheck
npm run build
npm run migrate:local
npm run migrate:local
npm run deploy:staging
npm run sweep -- https://staging-mcp.ariaxhan.com "$(git rev-parse HEAD)" staging
```

Deploy requires a clean checkout and embeds HEAD plus build time. It performs one
post-deploy sweep against that exact SHA, without readiness polling. Export
CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID through the credential manager.
FLEET_SWEEP_TOKEN must match Worker secret SWEEP_TOKEN. The probe credential
permits only fixed fixture dependency reads, no corpus access or arbitrary input.
Set it with `npx wrangler secret put SWEEP_TOKEN --env staging` and separately
for production. Never put secret values in command arguments or committed files.
The same fixture probe credential is stored as a GitHub Actions secret.

## Pipeline and promotion

Release order (`scripts/deploy.mjs`): apply expand migrations, sweep the existing
deployed build against the expanded schema, apply contract migrations, deploy,
then sweep the new build in its fixture namespace. Each failed phase stops later
effects. Existing applied migration files remain immutable. Contract files use
`NNNN_contract_NAME.sql`; all other SQL files are expansions or compatible
backfills. The intervening sweep proves compatibility only for its covered paths.

Before a release containing contract migrations, supply the protected local file
`artifacts/contract-approval-ENV.json`. Required fields: `commit`, `environment`,
`old_readers_retired: true`, `restore_pass: true`, `backup_sha256`,
`backup_location`, `verifier`. The verifier must be independent of the migration
producer. This receipt records exercised recovery and old-reader retirement,
not permission to reconstruct missing evidence. No contract migration exists in
the currently landed schema. `scripts/backup.mjs` (below) produces the
`backup_sha256`, `backup_location` and `restore_pass` fields.

Release receipts retain phase results in `artifacts/release-ENV-TIMESTAMP-PID.json`.
Sweeps retain their raw observations in the release receipt, including failures.
A route propagation failure does not authorize repeating the deploy. On a later
runner attempt, after the deployed SHA is available, verify without deploying:

```sh
node scripts/deploy.mjs staging --verify-only
node scripts/deploy.mjs production --verify-only
```

These commands make one surface check per sweep route. They require the same
clean checkout and fixture credential as release mode. A production release still
requires staging to pass at the same SHA. CI enforces this dependency.

CI runs on pushes and pull requests: clean npm install, dependency audit, unit and
SQLite migration tests, typecheck, dry-run bundle and repeated local migration.
Deploy runs its own test gates before staging. Same-repository pull requests deploy
to staging only. Main pushes and manual dispatch deploy staging, require its live
sweep to pass, then deploy production and sweep again. Deploy concurrency is
serialized. Fork pull requests never receive deployment credentials.
GitHub environments staging and production provide the environment control points.

GitHub secrets: CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID, FLEET_SWEEP_TOKEN.
The workflow archives every generated sweep receipt as an Actions artifact and
in the matching R2 bucket at fixture-ENV/sweeps/RUN-ATTEMPT.json. Workflow records
link to both. A failed sweep fails the release, including when receipt upload fails.

For a deliberate manual production release, first sweep staging at the same SHA,
then `npm run deploy:production`, then:

```sh
npm run sweep -- https://mcp.ariaxhan.com "$(git rev-parse HEAD)" production
npx wrangler r2 object put fleet-mcp-production-blobs/fixture-production/sweeps/manual-SHA.json --file artifacts/sweep-production.json --remote
```

Archive staging receipts likewise to fleet-mcp-staging-blobs under fixture-staging.
Use a unique release identifier instead of manual-SHA for each manual invocation.
Rollback Worker code with `npx wrangler rollback --env staging` (or production),
then sweep against the rolled-back SHA. D1 is forward-only: follow migrations/README.md.

## Surfaces and limits

- Staging: https://staging-mcp.ariaxhan.com/health
- Production: https://mcp.ariaxhan.com/health
- `/version`: exact deployed commit, build time, environment, scaffold stage.
- `/health`: public liveness only. No dependency details or credentials.
- `/internal/fixture`: credential-protected fixed fixture namespace checks for
  migrated D1, KV, R2 and both Durable Object classes, plus Browser binding presence.
- Unregistered routes remain disabled. Bounded authenticated spike routes are listed below.

Sweep reads deployed HTTP responses only, never local source files. Each check
records pass/fail and latency in artifacts/sweep-ENV.json. Failures still produce
a receipt and a failing exit status. Expected SHA and environment are mandatory;
HTTPS and redirect rejection prevent accidental credential forwarding.

## Shared core (issue #17)

Migration 0002 adds tokens, blobs, resources, versions, change_events, outbox,
idempotency and audit. Routes (all require a caller token, default deny):

- `GET /v1/docs/get?name=REPO/PATH[&version=N][&since_version=N][&max_age_s=S][&allow_stale=true][&consistency=cached|validated|strong]`
  (`context:read`): body plus `meta` (content_hash, version, cache_status,
  served_at, source_observed_at, last_validated_at, computed_at, source).
- `POST /v1/docs/publish` (`context:publish`): content-addressed body to R2, then
  one D1 batch for version, pointer, change event, outbox and idempotency record.
- `POST /v1/docs/delete` (`context:publish`): tombstone version (status deleted), same
  `expected_version` and idempotency rules as publish. Reads of a deleted current version return 410.
- `GET /v1/docs/history?name=REPO/PATH` (`context:read`): every version including tombstones.
- Writes carry `expected_version` (absent for a first version); a mismatch returns
  `version_conflict` with `current_version`. With `since_version=N` a read returns a unified
  diff when it is smaller than the body, else the full body with `delta_skipped`.
- `GET /v1/changes[?cursor=C]` (`context:read`): bootstrap summary or events after
  an opaque cursor bound to tenant, namespace, principal, policy revision and filter.

Migration 0012 adds outbox retry columns (attempts, next_attempt_at, last_error), computed_results,
fences, cache_leases and audit_recovery. The scheduled handler drains the outbox (`recoverOutbox`),
replays recovered completion audit rows (`reconcileAudit`) and prunes idempotency keys after
30 days (design decision). Deployed acceptance probe:
`FLEET_CORE_TOKEN=... node scripts/core-acceptance.mjs ORIGIN REPO/PATH docs/core/evidence/probe.json`.

Worker secret TOKEN_HMAC_KEY (keychain item fleet-mcp-token-hmac-ENV) verifies
caller tokens; without it protected routes fail closed with 503. Issue a token:
`FLEET_TOKEN_HMAC_KEY=... node scripts/issue-token.mjs ENV PRINCIPAL CAPS REPOS`.
Publish real files at HEAD: `FLEET_PUBLISH_TOKEN=... node scripts/publish.mjs ORIGIN DIR OWNER/REPO PATH...`.
The sweep adds core read, strong read, freshness_unmet and change feed checks
when FLEET_CORE_TOKEN is set. Source repos are limited by PERSONAL_SOURCE_REPOS
in src/core.ts. MCP transport is documented below. Full diffs, single-flight leases and fencing remain outside this bounded slice.

Browser execution, MCP negotiation, fixture write/idempotency
checks, auth matrix and runtime tools belong to the spike/build issues. Binding
presence is not Browser execution proof. No G1 or benchmark claim follows from
this infrastructure sweep. Custom domains are the canonical endpoints by the owner decision dated 2026-11-23.
The workers.dev origins remain fallback endpoints.

## Minimal Studio sidecar (spike, issue #12)

`sidecar/fleet-sidecar.mjs` is the outbound-only connector (PRD 2.6). It reads the
nexus-office runner DB read-only (rows for `sidecar/allowlist.toml` repos only; others
are counted in SQL, never read), runs the github credential probe (fixed status and
reason code, never CLI output) and hashes registered working-tree files under
realpath path protection. Requests are signed with an Ed25519 machine key held in
the keychain (`fleet-sidecar-machine-key-ENV`); the server stores only the public key.

```sh
node sidecar/fleet-sidecar.mjs enroll staging   # once: key to keychain, machine row via wrangler
node sidecar/fleet-sidecar.mjs once staging     # collect and push; outbox replays on failure
```

- `POST /ingest/fleet`: signed push (method, path, body SHA-256, timestamp, single-use nonce).
  Fleet events enter `/v1/changes` as `fleet_event` with the original `source_observed_at`;
  duplicates (by machine and event key) append nothing.
- `GET /v1/fleet/status` (`fleet:read`): connector `fresh|stale|offline`, probes, recent events.
  Probe liveness is never served stale: non-fresh reports `unknown` with `connector_offline`.
- `GET /v1/fleet/file-compare?repo=R&path=P` (`fleet:read`, `context:read`): sidecar working-tree
  hash vs the published core version: `match|diverged|unknown_local|unknown_published`, labeled
  `freshness` with the observation time.

Thresholds: stale after 180 s, offline after 900 s without a heartbeat (design decisions, src/connector.ts).

## Platform proof slice (#15)

- `POST /mcp`: authenticated Streamable HTTP, protocol `2025-06-18`, opaque
  token/policy-bound sessions. Initialization returns `mcp-session-id`; subsequent
  calls carry it. `DELETE /mcp` terminates it. An expired or foreign ID returns 404.
- Tool discovery filters by operation capability. Reads use existing protected
  routes, including authorization, audit and freshness checks. `doc://` resources
  are personal-project document reads. Progress uses POST response SSE.
- Cancellation releases the active observation, not the resumable application
  wait. `fleet_wait_for` retains `wait_id` across reconnect and deployment.
- `POST /ingest/verification`: signed registered-sidecar suite receipts.
  `POST /v1/verify/check`: `verify:read`, complete identity required, stale green
  denied unless explicitly requested as stale. The fixed named suite runs with
  `node sidecar/verification.mjs run staging` (or production).
- `POST /v1/render/jobs`: `verify:render`, bounded synthetic personal fixture only.
  `GET /v1/render/jobs/ID` and `/screenshot`: job state and retained PNG. Durable
  alarms own queued execution after initiating requests end. No arbitrary URL.
- Capture and open actual remote screenshots with
  `node scripts/platform-render-proof.mjs staging` (or production). It writes raw
  job receipts and PNGs under `artifacts/platform/`; inspect those exact PNGs.
- Actual Codex transport capture:
  `python3 scripts/codex-transport-proof.py initial`, `client-timeout`, `interrupt`,
  or `reconnect WAIT_ID`. Credentials remain in keychain/environment.

These commands are functional acceptance probes, not benchmark or pilot runs.
See [platform status](spike/platform.md), [token accounting](spike/token-accounting.md)
and [cost assessment](spike/cost.md). Independent G1 verdict remains #43.

## Operations (#27)

All limits and thresholds are design decisions in `src/ops.ts` (`LIMITS`, `THRESHOLDS`), not measured capacity.

- Admission: one global Durable Object (`OPS_GUARD`, class `OpsGuard`) serializes per-principal
  (120/min) and global (600/min) rate limits and per-tool concurrency (render 2, recall sync 1,
  GitHub reconcile 1, wait 16, default 8). Rejection: 429 with `retry_after_s`. Eviction resets
  windows and leases (fails open for at most one window; leases expire by deadline).
- Payload bounds per tool (default 64 KiB, publish 1.5 MB, recall sync 4 MB) on the bytes read: 413.
- Deadlines per tool (default 15 s, wait/sync/reconcile 25 s): 504 `deadline_exceeded`.
- Upstream (GitHub): at most 2 retries with backoff under a global retry budget (20% of calls,
  floor 5/min); circuit breaker opens after 5 consecutive failures for 60 s (503 `circuit_open`).
- Correlation IDs: caller `x-correlation-id` (8 to 64 of `[A-Za-z0-9_.-]`) or a generated UUID,
  echoed in the response header, the JSON `correlation_id`, audit rows and ops samples.
- Metrics: `GET /internal/ops` (fixture probe credential, aggregate values only): connector lag,
  webhook lag, feed coverage age, outbox backlog (server plus sidecar), stale-response age,
  upstream rate-limit remaining, render queue time, retry amplification, verification reuse by
  checker version, admission state and alerts. One-hour window, samples in D1 `ops_events`.
- Alerts: the 15 minute cron logs each alert as `{"event":"fleet.alert",...}` to Workers
  observability and writes `ops/metrics/latest.json` to R2. A missing required observation
  alerts as `unknown`, never as zero. Event-driven signals without samples are listed under
  `no_observation_in_window`. Samples older than 7 days are pruned.
- The post-deploy sweep checks `/internal/ops` and correlation echo. The between-migrations sweep
  skips them only when the live previous build does not advertise `ops` in `/version`.

## Backup and restore

Authoritative state: D1 and R2 blobs. KV is a disposable cache, rebuilt on read. R2 blob bodies are
content-addressed from published source commits and can be republished with `scripts/publish.mjs`.

```sh
node scripts/backup.mjs staging     # or production
```

Counts every table remotely, exports D1, archives the SQL at
`r2://fleet-mcp-ENV-blobs/ops/backups/STAMP-SHA.sql`, restores it into an isolated SQLite,
checks `integrity_check` and that each restored count lies between the counts taken before and
after export, and writes `artifacts/backup-ENV-STAMP.json`. Exercised on staging 2026-11-23:
30 tables, integrity ok, zero mismatches (receipt archived next to the backup in R2).

Restore a live database (destructive to current D1 state, owner decision required):

1. Preferred, last 30 days: `npx wrangler d1 time-travel info fleet-mcp-ENV --env ENV` for a
   bookmark, then `npx wrangler d1 time-travel restore fleet-mcp-ENV --env ENV --bookmark B`.
2. From an export: download it with `npx wrangler r2 object get BUCKET/KEY --file F --remote`,
   verify its SHA-256 against the receipt, create a fresh D1 database, `npx wrangler d1 execute
   NEW --remote --file F`, rebind `database_id` in wrangler.toml, deploy, and sweep.
3. After either: run the fixture sweep and `node scripts/backup.mjs ENV` again.

## OAuth connect for hosted MCP clients (muse-asks#125)

A hosted client (Muse) connects with no pasted token: it registers at `/oauth/register`
(return host must be on `OAUTH_REDIRECT_HOSTS`), sends the owner to `/oauth/authorize`,
and exchanges the code with PKCE at `/oauth/token` for an ordinary audited `fmt_` token.
Approval needs one armed single-use grant, created by an admin caller:

```sh
node scripts/fleetctl.mjs https://mcp.ariaxhan.com oauth arm \
  '{"principal_id":"muse:runtime","capabilities":["issue:read","recall:read","context:read"],"source_repos":["ariaxhan/fleet-mcp"],"ttl_hours":168}'
```

While a grant is armed, any client on an allowed return host that reaches the consent page first
consumes it. Arm only for a connect you expect; revoke the issued token by principal if the owner's
own approval then reports "Nothing to approve".
