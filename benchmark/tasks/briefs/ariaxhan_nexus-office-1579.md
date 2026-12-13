Owner: Nexus Office chat

## Goal
[watchdog-fix:receipt-trend-office-feed] com.aria.office-feed chronic receipt failure trend (72/163 ok = 44.2% in 7d)

### Deadline
2026-12-13T17:00:00-08:00

## Acceptance
- [ ] every `com.aria.office-feed` run in `receipts.jsonl` since the fix landed is ok (at least 5 consecutive), or the job is retired
- [ ] latest scheduled runs show `rc=0` and `proof_rc=0`

## Layer 1 - Source record (verbatim)

Source: https://github.com/ariaxhan/nexus-office/issues/1579 original body fetched2026-12-09; explicit canonical migration preserves entire legacy body verbatim

> Owner: Nexus Office chat.
> 
> ## Goal
> 
> Restore `com.aria.office-feed` to a healthy receipt ok-rate. Chronic job-receipt failure trend escalated by `com.nexus.job-receipts-trend-loop` (closed-loop job receipts trend consolidation, `ariaxhan/nexus-office#503`).
> 
> - **Job:** `com.aria.office-feed`
> - **Trend slug:** `receipt-trend-office-feed`
> - **Threshold triggered:** `chronic-low-ok (44.2% &lt; 95% over 163 &gt;= 20 runs)` (stated policy: 7d effective ok-rate `&lt; 95.0%` over `&gt;= 20` runs, OR strictly rising failure rate across `2+` consecutive 7d periods `P2 -&gt; P1 -&gt; P0` with `&gt;= 9` runs in `P0` and `&gt;= 2` runs in `P1, P2`)
> - **7d window (`P0`):** `72/163` effective ok (`44.2%`, `91` failed; rc distribution: `rc=1:73, rc=0:72, rc=124:16, rc=75:2, proof_fail:18`)
> - **Period trend (`P2 -&gt; P1 -&gt; P0`):** `40.2%` (`68/169`) -&gt; `39.9%` (`67/168`) -&gt; `44.2%` (`72/163`) (`steady (+4.3 pp ok vs P1)`)
> - **All-time receipts:** `1263/1741` effective ok (`72.5%`; all-time rc distribution: `rc=0:1263, rc=1:313, rc=124:154, rc=78:5, rc=70:4, rc=75:2`)
> - **Duration stats (`mean / p50 / p95 / max`):** `242.5s / 115s / 1020s / 31171s`
> - **First / last receipt:** `2026-09-27T00:05:17Z` .. `2026-12-09T18:00:05Z`
> - **Latest receipt status:** `FAILING (rc=1 at 2026-12-09T18:00:05Z)`
> 
> ## Approach
> 
> Read the failing receipts and the job's log, find why runs exit nonzero or fail proof, and fix it in the code or config that owns the job (or retire the job if its code is gone).
> 
> ## Acceptance
> 
> - [ ] every `com.aria.office-feed` run in `receipts.jsonl` since the fix landed is ok (at least 5 consecutive), or the job is retired
> - [ ] latest scheduled runs show `rc=0` and `proof_rc=0`
> 

Text SHA256: `fe950ade305c7c932735b3ca71e01d4d4f155743dddc7ba1c973c77220b3a0ae`

Source: Office native office-ask.json conversation c-f02d2c0d3e58470d, user message1000000210, request9aa38f61-c46f-47c8-ac92-67fcfe5d5cf5,2026-12-09T20:17:26Z

> review all the watchdog issues on hold and resolve them please. either fix the issue or verify it is already fixed and close them all out

Text SHA256: `6b9109d3360d37d6f64b9323d3d81be75c623062954bc857989eafff4879ea01`

## Layer 2 - Engineered instruction

### Do what
Review primary logs, fix confirmed defects, verify actual completion surface.

### Done when
All acceptance conditions hold.

### Non-goals
- Fabricated green or repeated restarts

### Key files
- receipts.jsonl

### Constraints

### Prior work

### Route
Review primary logs, fix confirmed defects, verify actual completion surface.

### Simplify
Fix the confirmed cause; let scheduled runs prove it.

### Concrete example
Consecutive scheduled runs with rc=0 and proof_rc=0.

### Known failure modes
- Product-external blockers recorded in evidence

### Who can do it
lane

### Needs GUI session
no - job logs and receipts only

### Deadline
2026-12-13T17:00:00-08:00

## Interpretation
Resolve existing watchdog alerts using first-party runtime evidence; retain unmet scheduled acceptance.

### Artifacts

### Evidence
- Root cause verified: isolated uv environments omitted runner-sdk; old SDK revision also lacks canonical_body export. All five uv calls now receive exact requirements-runtime.in SDK pin074356cfc7fad5977cf0a1558f6ab13e1b61e2e2. Actual isolated editorial and audio imports pass;4stubbed workflow tests and shell syntax check pass. Landed origin/main7277c55. Office deploy blocked by unrelated dirty files; scheduled shell reads landed files. Five genuine scheduled rc0/proof0runs remain pending. Full npm suite has documented pre-existing runner failures; focused changes pass.

### Never contains
- secret or credential values
- fabricated green results

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "every `com.aria.office-feed` run in `receipts.jsonl` since the fix landed is ok (at least 5 consecutive), or the job is retired"
    },
    {
      "done": false,
      "text": "latest scheduled runs show `rc=0` and `proof_rc=0`"
    }
  ],
  "artifacts": [],
  "deadline": "2026-12-13T17:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Root cause verified: isolated uv environments omitted runner-sdk; old SDK revision also lacks canonical_body export. All five uv calls now receive exact requirements-runtime.in SDK pin074356cfc7fad5977cf0a1558f6ab13e1b61e2e2. Actual isolated editorial and audio imports pass;4stubbed workflow tests and shell syntax check pass. Landed origin/main7277c55. Office deploy blocked by unrelated dirty files; scheduled shell reads landed files. Five genuine scheduled rc0/proof0runs remain pending. Full npm suite has documented pre-existing runner failures; focused changes pass."
  ],
  "goal": "[watchdog-fix:receipt-trend-office-feed] com.aria.office-feed chronic receipt failure trend (72/163 ok = 44.2% in 7d)",
  "instruction": {
    "constraints": [],
    "deadline": "2026-12-13T17:00:00-08:00",
    "do_what": "Review primary logs, fix confirmed defects, verify actual completion surface.",
    "done_when": "All acceptance conditions hold.",
    "example": "Consecutive scheduled runs with rc=0 and proof_rc=0.",
    "key_files": [
      "receipts.jsonl"
    ],
    "known_failure_modes": [
      "Product-external blockers recorded in evidence"
    ],
    "layer": 2,
    "needs_gui_session": "no - job logs and receipts only",
    "non_goals": [
      "Fabricated green or repeated restarts"
    ],
    "note": "Migrated 2026-12-11 from the v1 record to carry a deadline. Projection drift reconciled: the only body text outside the v1 record was a trailing \"### Who can do it\\n\\nlane\" section, now instruction.who_can_do_it.",
    "prior_work": [],
    "route": "Review primary logs, fix confirmed defects, verify actual completion surface.",
    "simplify": "Fix the confirmed cause; let scheduled runs prove it.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Resolve existing watchdog alerts using first-party runtime evidence; retain unmet scheduled acceptance.",
  "never_contains": [
    "secret or credential values",
    "fabricated green results"
  ],
  "owner": "Nexus Office chat",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "source": "https://github.com/ariaxhan/nexus-office/issues/1579 original body fetched2026-12-09; explicit canonical migration preserves entire legacy body verbatim",
        "text": "Owner: Nexus Office chat.\n\n## Goal\n\nRestore `com.aria.office-feed` to a healthy receipt ok-rate. Chronic job-receipt failure trend escalated by `com.nexus.job-receipts-trend-loop` (closed-loop job receipts trend consolidation, `ariaxhan/nexus-office#503`).\n\n- **Job:** `com.aria.office-feed`\n- **Trend slug:** `receipt-trend-office-feed`\n- **Threshold triggered:** `chronic-low-ok (44.2% < 95% over 163 >= 20 runs)` (stated policy: 7d effective ok-rate `< 95.0%` over `>= 20` runs, OR strictly rising failure rate across `2+` consecutive 7d periods `P2 -> P1 -> P0` with `>= 9` runs in `P0` and `>= 2` runs in `P1, P2`)\n- **7d window (`P0`):** `72/163` effective ok (`44.2%`, `91` failed; rc distribution: `rc=1:73, rc=0:72, rc=124:16, rc=75:2, proof_fail:18`)\n- **Period trend (`P2 -> P1 -> P0`):** `40.2%` (`68/169`) -> `39.9%` (`67/168`) -> `44.2%` (`72/163`) (`steady (+4.3 pp ok vs P1)`)\n- **All-time receipts:** `1263/1741` effective ok (`72.5%`; all-time rc distribution: `rc=0:1263, rc=1:313, rc=124:154, rc=78:5, rc=70:4, rc=75:2`)\n- **Duration stats (`mean / p50 / p95 / max`):** `242.5s / 115s / 1020s / 31171s`\n- **First / last receipt:** `2026-09-27T00:05:17Z` .. `2026-12-09T18:00:05Z`\n- **Latest receipt status:** `FAILING (rc=1 at 2026-12-09T18:00:05Z)`\n\n## Approach\n\nRead the failing receipts and the job's log, find why runs exit nonzero or fail proof, and fix it in the code or config that owns the job (or retire the job if its code is gone).\n\n## Acceptance\n\n- [ ] every `com.aria.office-feed` run in `receipts.jsonl` since the fix landed is ok (at least 5 consecutive), or the job is retired\n- [ ] latest scheduled runs show `rc=0` and `proof_rc=0`\n"
      },
      {
        "source": "Office native office-ask.json conversation c-f02d2c0d3e58470d, user message1000000210, request9aa38f61-c46f-47c8-ac92-67fcfe5d5cf5,2026-12-09T20:17:26Z",
        "text": "review all the watchdog issues on hold and resolve them please. either fix the issue or verify it is already fixed and close them all out"
      }
    ]
  },
  "title": "[watchdog-fix:receipt-trend-office-feed] com.aria.office-feed chronic receipt failure trend (72/163 ok = 44.2% in 7d)"
}
```
<!-- /vaults.issue/v1 -->

</details>

