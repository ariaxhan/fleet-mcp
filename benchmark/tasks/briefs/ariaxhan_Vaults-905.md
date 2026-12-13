Owner: Nexus Office chat.

## Goal
[watchdog-fix:unowned-issue-904-vaults] Unowned issue #904: Studio internal disk below 25% floor; retention exhausted (16% free)

## Approach
Restore intake eligibility using the existing completion criteria below; preserve the original scope and evidence verbatim.

## Acceptance
- [ ] #904 carries a named owner.

<details>
<summary>Original requests and provenance</summary>

Source: https://github.com/ariaxhan/Vaults/issues/905 legacy issue body; preserved verbatim during nexus-office#1538 intake repair, 2026-12-07. Original author message locator unavailable.

> Defect: ariaxhan/Vaults#904 opened 2026-12-04T08:16:02Z with no assignee and no named owner in its body — missing triage.
> 
> Evidence: https://github.com/ariaxhan/Vaults/issues/904 — "Studio internal disk below 25% floor; retention exhausted (16% free)". Created by ariaxhan, 0 comments, assignees [], no Owner line in the body. Goal: bring Studio internal free space back above the 25% floor vaults doctor enforces (16% free, ~85 GiB short); blocks ariaxhan/nexus-office#1366. Verified via the VM GitHub helper 2026-12-04T08:17Z.
> 
> Owner: Nexus Office chat.
> 
> Completion surface: #904 carries a named owner.
> 
> Stall: no fix dispatched — the all-issues hygiene watch (muse-asks-hygiene-watch, every 4h) verifies this issue on its surface and acts in the run that finds it stalled.

Text SHA256: `7652fac8a88443e0bbf99c4cdabec9acbd5a18795895ae3f0f9fa1d12f18547a`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
Format-only intake backfill: existing Completion surface or Acceptance prose becomes unchecked acceptance. Original body remains authoritative scope and evidence; no new implementation or publishing authority.

### Artifacts

### Evidence
- Intake repair: https://github.com/ariaxhan/nexus-office/issues/1538

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "#904 carries a named owner."
    }
  ],
  "approach": "Restore intake eligibility using the existing completion criteria below; preserve the original scope and evidence verbatim.",
  "artifacts": [],
  "dependencies": [],
  "evidence": [
    "Intake repair: https://github.com/ariaxhan/nexus-office/issues/1538"
  ],
  "goal": "[watchdog-fix:unowned-issue-904-vaults] Unowned issue #904: Studio internal disk below 25% floor; retention exhausted (16% free)",
  "interpretation": "Format-only intake backfill: existing Completion surface or Acceptance prose becomes unchecked acceptance. Original body remains authoritative scope and evidence; no new implementation or publishing authority.",
  "owner": "Nexus Office chat.",
  "requests": [
    {
      "source": "https://github.com/ariaxhan/Vaults/issues/905 legacy issue body; preserved verbatim during nexus-office#1538 intake repair, 2026-12-07. Original author message locator unavailable.",
      "text": "Defect: ariaxhan/Vaults#904 opened 2026-12-04T08:16:02Z with no assignee and no named owner in its body — missing triage.\n\nEvidence: https://github.com/ariaxhan/Vaults/issues/904 — \"Studio internal disk below 25% floor; retention exhausted (16% free)\". Created by ariaxhan, 0 comments, assignees [], no Owner line in the body. Goal: bring Studio internal free space back above the 25% floor vaults doctor enforces (16% free, ~85 GiB short); blocks ariaxhan/nexus-office#1366. Verified via the VM GitHub helper 2026-12-04T08:17Z.\n\nOwner: Nexus Office chat.\n\nCompletion surface: #904 carries a named owner.\n\nStall: no fix dispatched — the all-issues hygiene watch (muse-asks-hygiene-watch, every 4h) verifies this issue on its surface and acts in the run that finds it stalled."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "[watchdog-fix:unowned-issue-904-vaults] Unowned issue #904: Studio internal disk below 25% floor; retention exhausted (16% free)"
}
```
<!-- /vaults.issue/v1 -->

</details>

