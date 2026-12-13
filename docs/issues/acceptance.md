# Issue Context, issue 21

G0 and G1 review 2 are GO. Shared core issue 17 is closed, with runner verification
recorded at commit 293090578dfa0ac0bf54b878232336edd30eb272. The earlier attempt's
historical G1 NO-GO does not apply. Its artifact directory is unavailable in this lane.

D1 is the only issue and PR snapshot authority. KV is not a second snapshot path.
Reads enforce caller capabilities, the personal source allowlist, tenant and namespace,
caller freshness and explicit stale opt-in. Unchanged observations retain version and
computed time while advancing validation time. Changed observations append a snapshot
and feed event atomically. Durable epochs fence webhooks even before the first head exists.

Tools: issue_get, issue_list, issue_what_changed, issue_comment, pr_get and pr_list.
Resources: issue://{repo}/{number} and pr://{repo}/{number}.
HTTP routes: /v1/issues/get, /list, /changes, /comment and /v1/pulls/get, /list.
Comment requires issue:comment; reads require issue:read. Comments require repo, number,
body and idempotency_key. Freshness inputs are max_age_s, consistency and allow_stale.
Issue list filters are state, labels (comma-separated intersection), assignee,
updated_since and limit. Existing default list bound is retained at 100, a compatibility
choice. PR list defaults to 30 and supports state, head, base and limit.

Signed issue, comment, PR, review and check webhooks durably invalidate before refresh.
The scheduled reconciliation revisits tracked tenant/namespace/repo scopes on the
existing fifteen-minute cron (design decision, wrangler.toml). Full PR sweeps repair
missed review/check events that do not update PR updated_at. Reconciliation refuses
complete coverage on pagination exhaustion or observation failure. Check events without
PR references invalidate the repo. Admin /admin/sync/github reconciles both types.
Issue feed cursors bind the repo plus the core's caller and policy scope. Bootstrap
contains only issue and PR pointers, never document metadata.

Comment writes reserve a durable token-scoped key before one GitHub POST. Same key and
request returns the saved result; a different request returns idempotency_conflict.
A hidden marker recovers a successful POST whose response or receipt was lost. An
ambiguous request is never posted again: comment_write_pending requires later marker
recovery. Reservations are not pruned. This prioritizes no duplicate effects over
silently resubmitting an uncertain write. Confirmed and uncertain writes invalidate
snapshots. No real comment was posted during this attempt, as instructed.

PR snapshots include refs, head SHA, merge state, reviews, checks and paginated files.
Linked issues explicitly report body-closing-reference coverage; they do not claim
GitHub timeline linkage. Truncated file enumeration fails closed.

## Validation

Repository commands: npm test, npm run typecheck, npm run build (dry run only).
All 106 tests and forward migration checks passed ([raw output](test-results.txt));
typecheck passed and the [dry-run build output](build-results.txt) completed.
The tests cover offline stale refusal, scope denial before upstream access, missed
webhooks, concurrent observations, absent-head invalidation, comment retry/conflict,
response-loss recovery and PR files/checks/reviews.

Real-data command:

```sh
node_modules/.bin/tsx scripts/issue-context-proof.ts docs/issues/real-data.json
```

[Final real-data receipt](real-data-final.json) records GitHub issue 21 and nexus-office PR 1567,
including exact head SHA, file and check counts. It exercises the authenticated Worker
handler for issue reads and PR get implementation against actual GitHub API data with
the SQLite-backed D1 harness. It is functional validation, not benchmark evidence or
a deployed D1 claim. fleet-mcp has no PRs; its complete empty sweep is also recorded.
The first probe failed because fleet-mcp has no PRs. Its receipt was overwritten by
the successful retry, a recorded evidence-retention failure; it is not reconstructed.

The starting production /version reported 1bd6e3f0e641627667bc10e7085c720b41cb2b84
on 2026-12-13 UTC. No push or deployment was attempted. The trusted runner must land
this commit, apply migrations 0015 through 0017, and independently verify deployed
D1 and webhook delivery before closing issue 21. These producer checks do not replace
that verification. Shadow trial was ineligible because no existing failing isolated
credential-free comment/PR acceptance test existed before edits.
