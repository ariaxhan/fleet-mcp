Owner: Nexus Office chat.

## Goal
[watchdog-fix:dependabot-cross-spawn-nexus-office] Critical/high Dependabot alerts: cross-spawn 7.0.6 in package-lock.json (alerts #36 #37 #38)

## Approach
Restore intake eligibility using the existing completion criteria below; preserve the original scope and evidence verbatim.

## Acceptance
- [ ] Dependabot alerts #36, #37 and #38 closed (alert count down).

<details>
<summary>Original requests and provenance</summary>

Source: https://github.com/ariaxhan/nexus-office/issues/1498 legacy issue body; preserved verbatim during nexus-office#1538 intake repair, 2026-12-07. Original author message locator unavailable.

> Defect: three open Dependabot alerts on the same package in ariaxhan/nexus-office, all fixed by one dependency upgrade.
> 
> Evidence (checked 2026-12-06T04:22Z, all state open, assignees []):
> - Alert #36: critical, npm package cross-spawn, manifest package-lock.json, version 7.0.6 (transitive, development scope). Fixed in 7.1.0.
> - Alert #37: high, npm package cross-spawn, manifest package-lock.json, version 7.0.6 (transitive, development scope). Fixed in 7.1.0.
> - Alert #38: high, npm package cross-spawn, manifest package-lock.json, version 7.0.6 (transitive, development scope). Fixed in 7.1.1.
> 
> Fix path already open: Dependabot PR #1496 (created 2026-12-06T04:21:52Z) bumps cross-spawn 7.0.6 to 7.1.2, which covers all three alerts.
> 
> Owner: Nexus Office chat.
> 
> Completion surface: Dependabot alerts #36, #37 and #38 closed (alert count down).
> 
> Stall: no fix dispatched — the all-issues hygiene watch (muse-asks-hygiene-watch, every 4h) verifies this issue on its surface and acts in the run that finds it stalled.

Text SHA256: `7fb73500e4fed96f8e0524f9a5ed9f1b987a33608598b262135a6e5e9c8d1317`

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
      "text": "Dependabot alerts #36, #37 and #38 closed (alert count down)."
    }
  ],
  "approach": "Restore intake eligibility using the existing completion criteria below; preserve the original scope and evidence verbatim.",
  "artifacts": [],
  "dependencies": [],
  "evidence": [
    "Intake repair: https://github.com/ariaxhan/nexus-office/issues/1538"
  ],
  "goal": "[watchdog-fix:dependabot-cross-spawn-nexus-office] Critical/high Dependabot alerts: cross-spawn 7.0.6 in package-lock.json (alerts #36 #37 #38)",
  "interpretation": "Format-only intake backfill: existing Completion surface or Acceptance prose becomes unchecked acceptance. Original body remains authoritative scope and evidence; no new implementation or publishing authority.",
  "owner": "Nexus Office chat.",
  "requests": [
    {
      "source": "https://github.com/ariaxhan/nexus-office/issues/1498 legacy issue body; preserved verbatim during nexus-office#1538 intake repair, 2026-12-07. Original author message locator unavailable.",
      "text": "Defect: three open Dependabot alerts on the same package in ariaxhan/nexus-office, all fixed by one dependency upgrade.\n\nEvidence (checked 2026-12-06T04:22Z, all state open, assignees []):\n- Alert #36: critical, npm package cross-spawn, manifest package-lock.json, version 7.0.6 (transitive, development scope). Fixed in 7.1.0.\n- Alert #37: high, npm package cross-spawn, manifest package-lock.json, version 7.0.6 (transitive, development scope). Fixed in 7.1.0.\n- Alert #38: high, npm package cross-spawn, manifest package-lock.json, version 7.0.6 (transitive, development scope). Fixed in 7.1.1.\n\nFix path already open: Dependabot PR #1496 (created 2026-12-06T04:21:52Z) bumps cross-spawn 7.0.6 to 7.1.2, which covers all three alerts.\n\nOwner: Nexus Office chat.\n\nCompletion surface: Dependabot alerts #36, #37 and #38 closed (alert count down).\n\nStall: no fix dispatched — the all-issues hygiene watch (muse-asks-hygiene-watch, every 4h) verifies this issue on its surface and acts in the run that finds it stalled."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "[watchdog-fix:dependabot-cross-spawn-nexus-office] Critical/high Dependabot alerts: cross-spawn 7.0.6 in package-lock.json (alerts #36 #37 #38)"
}
```
<!-- /vaults.issue/v1 -->

</details>

