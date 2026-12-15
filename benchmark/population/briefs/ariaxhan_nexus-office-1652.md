Owner: Nexus Office chat

## Goal
Itinerator always generates all requested days; one duplicate lane stopped and the final prompt is live.

### Deadline
2026-12-16T12:00:00-08:00

## Acceptance
- [x] Only one Itinerator lane ran; rumi stopped, no partial changes. CHECK: /tmp/itinerator-duplicate-lanes-report-2026-12-09.md
- [x] Live bundle contains the final prompt phrase 'Never write generic labels like'. CHECK: grep the itinerator.org main.*.js bundle
- [ ] 5/5 live 3-day generations (4B and forced 2B fallback) contain Day 1, Day 2 and Day 3. CHECK: headed Chrome + WebGPU on itinerator.org, outputs saved

## Layer 1 - Source record (verbatim)

Source: Coordinator brief (main voice call, Dec 9, 2026, ~21:29 PT), quoted verbatim in /tmp/itinerator-fix-report-2026-12-09.md lines 4-5. Native locator not on file.

> look at itinerator find the repo and everything I think we should update it so it actually works.

Text SHA256: `3fbe477739751021a24c4d03e2becb47a6edaa4d7b75b8cdd95cd9e43e66e5ac`

Source: Coordinator brief relayed to the lane (Studio, 2026-12-09); Aria's native first-party locator not on file on the Studio (/tmp/itinerator-duplicate-lanes-report-2026-12-09.md line 4). Aria's own words for this step: not on file.

> Stop one of the two duplicate Itinerator lanes, keep the other, and confirm the final rewritten prompt lands.

Text SHA256: `03fa8190f1b2432dc9316e442c82fe17daf1ed109e6a75ac2b55625ed7003ab1`

## Layer 2 - Engineered instruction

### Do what
Keep one Itinerator lane (zinu), stop the duplicate (rumi), confirm the final prompt is live; then fix the ~1-in-3 runs where Qwen3.5-4B stops after Day 1 of 3.

### Done when
Duplicate lane gone and final prompt live; 5 of 5 live 3-day runs on itinerator.org produce 3 days.

### Non-goals
- Redoing work already landed (see prior_work)

### Key files
- itinerator-react/src/services/webllm.js

### Constraints
- Verify on the live surface, not a recap

### Prior work
- Model swap issue (this audit, item 1)
- b3791f9, 0208021

### Route
See artifacts; the lane report holds the exact commands run.

### Simplify
Smallest change that makes Done when hold.

### Concrete example
Duplicate lane gone and final prompt live; 5 of 5 live 3-day runs on itinerator.org produce 3 days.

### Known failure modes
- Lane reports are claims until re-checked live

### Who can do it
lane

### Needs GUI session
no - filing record only; the work runs headless (no keychain read or screen needed)

### Deadline
2026-12-16T12:00:00-08:00

## Interpretation
Day-count truncation (stops after Day 1 of 3, ~1 in 3 on 4B) is reported in /tmp/itinerator-model-swap-report-2026-12-09.md caveat; no fix commit on ariaxhan/itinerator after 8c54893 as of filing. Left open.

### Artifacts
- /tmp/itinerator-duplicate-lanes-report-2026-12-09.md
- /tmp/itinerator-fix-report-2026-12-09.md
- /tmp/itinerator-model-swap-report-2026-12-09.md

### Evidence
- Duplicate lane stop: hcom stop rumi + kill 48061
- ariaxhan/itinerator HEAD 8c54893 (2026-12-10T06:13Z); no later commit
- Live bundle main.064f0b7c.js has the final prompt phrase

### Never contains
- Token or secret values
- Paraphrase presented as Aria's words

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": true,
      "text": "Only one Itinerator lane ran; rumi stopped, no partial changes. CHECK: /tmp/itinerator-duplicate-lanes-report-2026-12-09.md"
    },
    {
      "done": true,
      "text": "Live bundle contains the final prompt phrase 'Never write generic labels like'. CHECK: grep the itinerator.org main.*.js bundle"
    },
    {
      "done": false,
      "text": "5/5 live 3-day generations (4B and forced 2B fallback) contain Day 1, Day 2 and Day 3. CHECK: headed Chrome + WebGPU on itinerator.org, outputs saved"
    }
  ],
  "artifacts": [
    "/tmp/itinerator-duplicate-lanes-report-2026-12-09.md",
    "/tmp/itinerator-fix-report-2026-12-09.md",
    "/tmp/itinerator-model-swap-report-2026-12-09.md"
  ],
  "deadline": "2026-12-16T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Duplicate lane stop: hcom stop rumi + kill 48061",
    "ariaxhan/itinerator HEAD 8c54893 (2026-12-10T06:13Z); no later commit",
    "Live bundle main.064f0b7c.js has the final prompt phrase"
  ],
  "goal": "Itinerator always generates all requested days; one duplicate lane stopped and the final prompt is live.",
  "instruction": {
    "constraints": [
      "Verify on the live surface, not a recap"
    ],
    "deadline": "2026-12-16T12:00:00-08:00",
    "do_what": "Keep one Itinerator lane (zinu), stop the duplicate (rumi), confirm the final prompt is live; then fix the ~1-in-3 runs where Qwen3.5-4B stops after Day 1 of 3.",
    "done_when": "Duplicate lane gone and final prompt live; 5 of 5 live 3-day runs on itinerator.org produce 3 days.",
    "example": "Duplicate lane gone and final prompt live; 5 of 5 live 3-day runs on itinerator.org produce 3 days.",
    "key_files": [
      "itinerator-react/src/services/webllm.js"
    ],
    "known_failure_modes": [
      "Lane reports are claims until re-checked live"
    ],
    "layer": 2,
    "needs_gui_session": "no - filing record only; the work runs headless (no keychain read or screen needed)",
    "non_goals": [
      "Redoing work already landed (see prior_work)"
    ],
    "note": "Filed retroactively from the Dec 9, 2026 lane-issue audit (/tmp/lane-issue-audit-report-2026-12-09.md on Studio).",
    "prior_work": [
      "Model swap issue (this audit, item 1)",
      "b3791f9, 0208021"
    ],
    "route": "See artifacts; the lane report holds the exact commands run.",
    "simplify": "Smallest change that makes Done when hold.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Day-count truncation (stops after Day 1 of 3, ~1 in 3 on 4B) is reported in /tmp/itinerator-model-swap-report-2026-12-09.md caveat; no fix commit on ariaxhan/itinerator after 8c54893 as of filing. Left open.",
  "never_contains": [
    "Token or secret values",
    "Paraphrase presented as Aria's words"
  ],
  "owner": "Nexus Office chat",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "source": "Coordinator brief (main voice call, Dec 9, 2026, ~21:29 PT), quoted verbatim in /tmp/itinerator-fix-report-2026-12-09.md lines 4-5. Native locator not on file.",
        "text": "look at itinerator find the repo and everything I think we should update it so it actually works."
      },
      {
        "source": "Coordinator brief relayed to the lane (Studio, 2026-12-09); Aria's native first-party locator not on file on the Studio (/tmp/itinerator-duplicate-lanes-report-2026-12-09.md line 4). Aria's own words for this step: not on file.",
        "text": "Stop one of the two duplicate Itinerator lanes, keep the other, and confirm the final rewritten prompt lands."
      }
    ]
  },
  "title": "Itinerator writes every requested day (stops after Day 1)"
}
```
<!-- /vaults.issue/v1 -->

</details>

