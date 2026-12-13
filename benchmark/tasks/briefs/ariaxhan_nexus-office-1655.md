Owner: Nexus Office chat

## Goal
A task moved from On Hold to Needs You goes back to queued by itself once every issue it named is closed.

### Deadline
2026-12-16T12:00:00-08:00

## Acceptance
- [x] runner-sdk 547674b on main. CHECK: git -C runner-sdk branch -r --contains 547674b
- [ ] Live proof: nexus-office#1601 has the comment 'auto-release pickup confirmed' and is closed. CHECK: gh issue view 1601 --repo ariaxhan/nexus-office --comments

## Layer 1 - Source record (verbatim)

Source: Aria's exact words for this mechanism: not on file. Commit 547674b message cites 'Aria Dec 9 2026: open issue is queued or Needs You' (a relay, not her words).

> not on file

Text SHA256: `3433029090c01dc26f62c46ae299c1a30bc32b254d2748078f1a2fbb6acb95f4`

## Layer 2 - Engineered instruction

### Do what
Runner sweep (with wake_holds, every 5 min) releases needs-human tasks born from a wait when all named issues close; prove it live on test issue #1601.

### Done when
Test issue nexus-office#1601 is released, picked up, commented 'auto-release pickup confirmed' and closed.

### Non-goals
- Redoing work already landed (see prior_work)

### Key files
- runner-sdk/runner_sdk (wake_holds sweep)

### Constraints
- Verify on the live surface, not a recap

### Prior work
- On-hold clear (this audit, item 15)

### Route
See artifacts; the lane report holds the exact commands run.

### Simplify
Smallest change that makes Done when hold.

### Concrete example
Test issue nexus-office#1601 is released, picked up, commented 'auto-release pickup confirmed' and closed.

### Known failure modes
- Lane reports are claims until re-checked live

### Who can do it
lane

### Needs GUI session
no - filing record only; the work runs headless (no keychain read or screen needed)

### Deadline
2026-12-16T12:00:00-08:00

## Interpretation
Left open: #1601 was OPEN with no comment when this was filed, so the release is unproven live.

### Artifacts
- /tmp/ny-test-body.md

### Evidence
- runner-sdk 547674b (2026-12-09 22:25 PT)
- #1600 closed; #1601 OPEN, 0 comments at filing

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
      "text": "runner-sdk 547674b on main. CHECK: git -C runner-sdk branch -r --contains 547674b"
    },
    {
      "done": false,
      "text": "Live proof: nexus-office#1601 has the comment 'auto-release pickup confirmed' and is closed. CHECK: gh issue view 1601 --repo ariaxhan/nexus-office --comments"
    }
  ],
  "artifacts": [
    "/tmp/ny-test-body.md"
  ],
  "deadline": "2026-12-16T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "runner-sdk 547674b (2026-12-09 22:25 PT)",
    "#1600 closed; #1601 OPEN, 0 comments at filing"
  ],
  "goal": "A task moved from On Hold to Needs You goes back to queued by itself once every issue it named is closed.",
  "instruction": {
    "constraints": [
      "Verify on the live surface, not a recap"
    ],
    "deadline": "2026-12-16T12:00:00-08:00",
    "do_what": "Runner sweep (with wake_holds, every 5 min) releases needs-human tasks born from a wait when all named issues close; prove it live on test issue #1601.",
    "done_when": "Test issue nexus-office#1601 is released, picked up, commented 'auto-release pickup confirmed' and closed.",
    "example": "Test issue nexus-office#1601 is released, picked up, commented 'auto-release pickup confirmed' and closed.",
    "key_files": [
      "runner-sdk/runner_sdk (wake_holds sweep)"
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
      "On-hold clear (this audit, item 15)"
    ],
    "route": "See artifacts; the lane report holds the exact commands run.",
    "simplify": "Smallest change that makes Done when hold.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Left open: #1601 was OPEN with no comment when this was filed, so the release is unproven live.",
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
        "source": "Aria's exact words for this mechanism: not on file. Commit 547674b message cites 'Aria Dec 9 2026: open issue is queued or Needs You' (a relay, not her words).",
        "text": "not on file"
      }
    ]
  },
  "title": "Needs You items return to the queue when the issues they wait on close"
}
```
<!-- /vaults.issue/v1 -->

</details>

