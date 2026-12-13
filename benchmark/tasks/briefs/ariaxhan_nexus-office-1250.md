## Goal

Stop the recurring error signature in `com.aria.office-feed`. Escalated by `com.nexus.job-logs-loop` (closed-loop job logs consolidation, `ariaxhan/nexus-office#504`).

- **Job:** `com.aria.office-feed`
- **Signature slug:** `job-log-office-feed-rc124-1c7ed623`
- **Normalized signature:** `rc=124 | weather fetch failed, retrying in 180s: URLError(TimeoutError('_ssl.c:1064: The handshake operation timed out'))`
- **Occurrences:** `34` in 7d window (`34` total across `1` consolidation run(s); threshold: `>=20` in window or `>=3` consolidation runs)
- **First / last seen:** `2026-11-20T16:00:06Z` .. `2026-11-25T17:00:06Z`
- **Sample log line numbers:** `[10784, 10815, 21300, 21309, 21318, 21327, 21336, 21345, 21354, 21363]`
- **Latest job run status:** `FAILING (rc=124 at 2026-11-25T17:00:06Z)`
- **Trend vs prior run:** `new (+34)`

## Approach

Read the job's log around the sample lines, find the root cause of the signature, and fix it in the code or config that owns the job (or retire the job if its code is gone).

## Acceptance

- [ ] signature `job-log-office-feed-rc124-1c7ed623` absent from the `com.aria.office-feed` job log in every run since the fix (at least 3 consecutive)
- [ ] `com.aria.office-feed` completes consecutive scheduled runs with `rc=0` and `proof_rc=0` in `receipts.jsonl` (or the job is retired)

