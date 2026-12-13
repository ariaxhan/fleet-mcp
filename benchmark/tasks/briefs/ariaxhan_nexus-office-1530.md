Owner: Nexus Office chat

## Goal
The Papers framing records an empty library before its live request finishes.

## Approach
Repair the capture readiness condition; preserve the false-empty PNG and compare a fresh live capture.

## Acceptance
- [ ] The live Papers framing waits for loaded data or records an explicit readiness failure.
- [ ] The capture shows the live library instead of a false zero count.

<details>
<summary>Original requests and provenance</summary>

Source: Aria, Nexus Office side chat, 2026-12-07 16:25 PT; relayed verbatim in ariaxhan/nexus-office#1529

> we had issues with git lock stuff, stress test it to verify the fix actually works. same thing across the system. file a nexus wide stress test to identify potential issues, run edge cases, and overall stablize the system. this includes looking in detail at all the logs and records we have and seeing where we can use the data to improve the system. and this should be a regularly scheduled exercise, including prompt injection and hacking kind of tests too. red team the fuck out of it.

Text SHA256: `2d57c845c1fa0e6de63d8a2c2fd91b876b7edf1eb582778016e362308a704b5e`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
Concrete finding from #1529 stress exercise; implementation and diagnosis are agent findings, separate from the request.

### Artifacts
- docs/stress-exercise.md

### Evidence
- #1529 exercise, 2026-12-07: shots/app-papers.png shows 0 of 0; shots/app-summary.png shows 770 papers.
- Live GET /api/papers?q=&amp;topic=&amp;sort=new returned 770 items in 1.64-1.70 seconds; ShotHarness waits 1.2 seconds.

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "The live Papers framing waits for loaded data or records an explicit readiness failure."
    },
    {
      "done": false,
      "text": "The capture shows the live library instead of a false zero count."
    }
  ],
  "approach": "Repair the capture readiness condition; preserve the false-empty PNG and compare a fresh live capture.",
  "artifacts": [
    "docs/stress-exercise.md"
  ],
  "dependencies": [],
  "evidence": [
    "#1529 exercise, 2026-12-07: shots/app-papers.png shows 0 of 0; shots/app-summary.png shows 770 papers.",
    "Live GET /api/papers?q=&topic=&sort=new returned 770 items in 1.64-1.70 seconds; ShotHarness waits 1.2 seconds."
  ],
  "goal": "The Papers framing records an empty library before its live request finishes.",
  "interpretation": "Concrete finding from #1529 stress exercise; implementation and diagnosis are agent findings, separate from the request.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Aria, Nexus Office side chat, 2026-12-07 16:25 PT; relayed verbatim in ariaxhan/nexus-office#1529",
      "text": "we had issues with git lock stuff, stress test it to verify the fix actually works. same thing across the system. file a nexus wide stress test to identify potential issues, run edge cases, and overall stablize the system. this includes looking in detail at all the logs and records we have and seeing where we can use the data to improve the system. and this should be a regularly scheduled exercise, including prompt injection and hacking kind of tests too. red team the fuck out of it."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Make the Papers screenshot wait for its live data"
}
```
<!-- /vaults.issue/v1 -->

</details>

