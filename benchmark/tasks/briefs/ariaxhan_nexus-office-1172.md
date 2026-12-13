## Goal

Stop the recurring error signature in `com.aria.office-serve`. Recurring job-log error signature escalated by `com.nexus.job-logs-loop` (closed-loop job logs consolidation, `ariaxhan/nexus-office#504`).

- **Job:** `com.aria.office-serve`
- **Signature slug:** `job-log-office-serve-daemon-f3350b80`
- **Normalized signature:** `daemon | [office] {"detail":"Unknown session","duration_ms":<MS>,"event":"request","exception":"ValueError","method":"GET","outcome":"error","path":"/v1/sessions/events","request_id":"<UUID`
- **Occurrences:** `58` in 7d window (`58` total across `1` consolidation run(s); threshold: `>=20` in window or `>=3` consolidation runs)
- **First / last seen:** `2026-11-17T12:19:18Z` .. `2026-11-17T18:57:39Z`
- **Sample log line numbers:** `[787834, 787835, 787840, 787841, 787845, 787848, 787849, 787853, 787854, 787857]`
- **Latest job run status:** `daemon/no-exit-banner`
- **Trend vs prior run:** `steady (+0, active)`

## Approach

Read the job log around the sample lines, find the root cause of the signature, and fix it in the code or config that owns the job (or retire the job if its code is gone).

## Acceptance

- [ ] signature `job-log-office-serve-daemon-f3350b80` absent from the `com.aria.office-serve` job log for 24h after the fix
- [ ] `com.aria.office-serve` completes consecutive scheduled runs with `rc=0` and `proof_rc=0` in `receipts.jsonl` (or the job is retired)

