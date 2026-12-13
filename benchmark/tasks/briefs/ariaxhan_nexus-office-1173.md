## Goal

Restore `com.aria.office-feed` to a healthy receipt ok-rate. Chronic job-receipt failure trend escalated by `com.nexus.job-receipts-trend-loop` (closed-loop job receipts trend consolidation, `ariaxhan/nexus-office#503`).

- **Job:** `com.aria.office-feed`
- **Trend slug:** `receipt-trend-office-feed`
- **Threshold triggered:** `chronic-low-ok (84.8% < 95% over 164 >= 20 runs), rising-failure-trend-2p (P2 -> P1 -> P0)` (stated policy: 7d effective ok-rate `< 95.0%` over `>= 20` runs, OR strictly rising failure rate across `2+` consecutive 7d periods `P2 -> P1 -> P0` with `>= 9` runs in `P0` and `>= 2` runs in `P1, P2`)
- **7d window (`P0`):** `139/164` effective ok (`84.8%`, `25` failed; rc distribution: `rc=0:139, rc=1:25`)
- **Period trend (`P2 -> P1 -> P0`):** `94.5%` (`171/181`) -> `99.4%` (`167/168`) -> `84.8%` (`139/164`) (`rising-failure-2p (-14.6 pp ok vs P1)`)
- **All-time receipts:** `1048/1233` effective ok (`85.0%`; all-time rc distribution: `rc=0:1048, rc=1:163, rc=124:13, rc=78:5, rc=70:4, proof_fail:3`)
- **Duration stats (`mean / p50 / p95 / max`):** `152.8s / 85s / 390s / 31171s`
- **First / last receipt:** `2026-09-27T00:05:17Z` .. `2026-11-18T18:00:06Z`
- **Latest receipt status:** `FAILING (rc=1 at 2026-11-18T18:00:06Z)`

## Approach

Read the failing receipts and the job log, find why runs exit nonzero or fail proof, and fix it in the code or config that owns the job (or retire the job if its code is gone).

## Acceptance

- [ ] every `com.aria.office-feed` run in `receipts.jsonl` since the fix landed is ok (at least 5 consecutive), or the job is retired
- [ ] latest scheduled runs show `rc=0` and `proof_rc=0`


