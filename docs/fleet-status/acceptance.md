# Fleet Status full build

Issue: ariaxhan/fleet-mcp#22. Personal-project corpus only.

Signed flight ingestion writes durable events and transactional outbox notifications.
Connector job inserts and state changes append ordered events in the same transaction.
The core outbox fans these events out to namespace WaitHubs and retries failed delivery.
Job waits read D1 and retained target transitions, including transitions between observation windows.
A disconnect releases the observer while retaining its wait registration. Responses include connector status.

The full Fleet tools include job reads, scoped job pagination, preflight, and flight/job resource templates.
Job cursors bind caller scope and state filter. Revoked machines disappear from reads and waits.
Status reads bypass caches and retain original observation timestamps.

## Preflight

`fleet_preflight` takes `account` and `needs`. `server` checks the server database.
`server:github` probes the Worker's GitHub credential on every request, without returning provider bodies.
Local needs are `github`, `claude-oauth`, `codex-oauth`, `wrangler`, and `checkout:<registered-checkout-id>`.
The sidecar currently supports its default credential profile and one checkout per repository.
Unsupported needs and offline local capabilities return unknown. Only requested needs determine `go` and `blocked_needs`.

A new local check queues a typed job and returns `unknown` with `probe_pending` and `job_id`.
Wait for that job through `fleet_wait_for`, then resume preflight with `job_ids: {"<need>": "<job_id>"}`.
A completed job is accepted only with a matching observation newer than job creation, within the observation freshness window.
Start a new check without `job_ids` when launching a new operation. There is no credential cache or secret upload.

Trusted operators enroll existing principal/account/machine tuples in `preflight_accounts` after applying migrations.
Use the existing authenticated D1 administration rail, with actual registered values:

```sql
INSERT INTO preflight_accounts
  (account_id, principal_id, tenant_id, namespace_id, machine_id, credential_profile_id)
VALUES ('<account>', '<existing-principal>', '<tenant>', '<namespace>', '<registered-machine>', 'default');
```

No public account enrollment route is added. Callers need `preflight:probe`; Fleet reads require `fleet:read`.

## Verification

Run the repository suite serially when this host's parallel load exceeds the Render tests' timing budgets:

```sh
node_modules/.bin/tsx --test --test-concurrency=1 tests/*.test.ts
python3 tests/migrations.py
npm run typecheck
npm run build
node scripts/fleet-status-local.mjs artifacts/fleet-status-local.json
```

The HTTP acceptance command starts the actual Worker with local Cloudflare bindings, signs requests with an ephemeral
registered machine, collects only `ariaxhan/fleet-mcp` runner events, and executes real sidecar checkout jobs against this checkout.
It checks original flight timestamps, independent job waiters, completion fanout, durable resume, full status job reads,
and fresh local checkout preflight alongside independent server checks. It stops its Worker and removes its private database.
Set `FLEET_RUNNER_DB` to the runner SQLite path on another host. No owner credentials or production writes are needed.

The final serial suite passed all 101 tests ([raw output](evidence/tests-serial.log)); forward migrations, typecheck and dry build passed ([typecheck](evidence/typecheck.log), [build](evidence/build.log)).

Evidence is under [evidence](evidence/). The local HTTP receipt proves this code on the actual Worker runtime with real personal
runner/checkout observations. It does not claim production deployment or independent verification.
The trusted runner owns landing, deployment, independent verification and issue closure, per this task's instructions.
The production read at the start of this attempt reported the existing build and stale/offline flights, not this implementation.

Default `npm test` was attempted and its Render timing failures are preserved in `npm-test-parallel.log`.
The serial suite, migration, type and build receipts show the completed validation separately.
Build and typecheck logs have trailing whitespace normalized.

## Local shadow collection

The required pre-edit enqueue was attempted after the isolated job-wait test failed with `400 !== 200`.
The runner queue resolved inside the source root and recursively copied itself, failing with `shutil.Error` and
`[Errno 63] File name too long`. Queue id: `2a69323b8d7fbd772c0d`.
The partial recursive copy was removed to stop disk growth. No runnable model receipt existed, no model output was applied,
and no success review was written. The failure was recorded with `agentdb learn` for future runner work.

## Publication recovery, 2026-12-12

The previous commit 5335d204ae8b277487bc6f1a6cd2f463aee189ff was preserved but did not land.
The trusted publication rebase conflicted in src/mcp.ts with intervening Handoff and Issue Context additions.
This attempt restored that commit onto current main, preserving both tool groups and all resource templates.
The combined-caller regression test checks the conflict resolution.

This attempt ran npm test successfully, including forward migrations, plus typecheck and dry build.
Receipts: tests-resume.log and build-resume.log. The added integration test also passes separately.
worker-http-resume.json records this attempt's actual Worker HTTP acceptance with real personal runner events,
signed sidecar jobs, independent wait fanout, durable resume, and server/local preflight isolation.
No production writes or deployment occurred. The trusted runner still owns publication and final verification.

No second local shadow was enqueued: this attempt resumes the preserved implementation rather than a new bounded
implementation contract with an existing failing isolated acceptance test. The original failed enqueue is preserved above.
