Owner: Nexus Office chat

## Goal
Opening an issue shows a collapsed body with the buttons and options visible, tap to expand to the full body.

### Deadline
2026-12-10T12:00:00-08:00

## Acceptance
- [ ] Issue body is a single collapsible component, collapsed by default, in the issue detail view. CHECK: open an issue in the app, body starts collapsed
- [ ] Tap expands to the full body. CHECK: tap the collapsed body, full body shows
- [ ] Buttons and options are visible on screen without scrolling past the body. CHECK: open an issue, options visible with body collapsed
- [ ] New build installed on Aria's iPhone with the change. CHECK: build number and live verification on the phone-size simulator

## Layer 1 - Source record (verbatim)

Source: Main chat c9a881cd-2504-4f11-8d8a-6d475535e358, message 01a25f2b-30de-777c-abb7-490a48917e8a, Dec 10, 2026, 00:57:11 PST, voice call. SHA256 be5939922ee15067835cb10c366bd29be1709a8a67935539fa0b22eaf69ce439

> Can you actually make it so that like when I open it and it shows like the issue body, instead of showing the full thing, like can you make the whole thing like collapsible because I have to like scroll through the massive thing to try and get to the bottom. So just make it collapsed and then like I can just click into it to like see the full thing but like don't give me the whole like description like the entire issue body like don't put it all there in the one place. Like make it one like one component so I can very easily just see everything else on the screen like all the other buttons and options.

Text SHA256: `be5939922ee15067835cb10c366bd29be1709a8a67935539fa0b22eaf69ce439`

## Layer 2 - Engineered instruction

### Do what
Make the issue body a single collapsible component in the issue detail view, collapsed by default, tap to expand to the full body; keep the buttons and options visible on screen without scrolling past the body. Build, test on the phone-size simulator with the live server, and install the new build on Aria's iPhone the same way as Build 54.

### Done when
Body starts collapsed, expands on tap, options visible without scrolling, and the new build is installed on Aria's iPhone.

### Non-goals
- Changing the issue body content itself

### Key files
- app/Shared/SummaryViews.swift
- app/Shared/GitHubActions.swift

### Constraints
- Verify on the live surface, not a recap

### Prior work
- JSON expanded app issue view fixed Dec 9, 2026 (commit 8f5b33f)

### Route
Lane brief ~/workspace/lane-briefs/issue-body-collapse.txt; lane report lands at /tmp/issue-body-collapse-report-2026-12-10.md on the Studio.

### Simplify
Smallest change that makes Done when hold.

### Concrete example
Body starts collapsed, expands on tap, options visible without scrolling, and the new build is installed on Aria's iPhone.

### Known failure modes
- Lane reports are claims until re-checked live

### Who can do it
lane

### Needs GUI session
yes - building, signing, and installing the app on the iPhone needs a logged-in GUI session on the MacBook, the same way Build 54 was installed

### Deadline
2026-12-10T12:00:00-08:00

## Interpretation
Aria asked for the whole issue body to become one collapsible component, collapsed by default, so she can see everything else on screen without scrolling through the massive body.

### Artifacts

### Evidence
- A Studio Claude lane is already working on it (task proc_7c40250ecc45, brief ~/workspace/lane-briefs/issue-body-collapse.txt); no issue existed when the lane was dispatched, and Aria asked if an issue was made.
- Prior related work: JSON expanded app issue view fixed Dec 9, 2026 (nexus-office commit 8f5b33f, &lt;details&gt; block closed box tap open); this change collapses the whole body by default, which that fix did not do.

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
      "done": false,
      "text": "Issue body is a single collapsible component, collapsed by default, in the issue detail view. CHECK: open an issue in the app, body starts collapsed"
    },
    {
      "done": false,
      "text": "Tap expands to the full body. CHECK: tap the collapsed body, full body shows"
    },
    {
      "done": false,
      "text": "Buttons and options are visible on screen without scrolling past the body. CHECK: open an issue, options visible with body collapsed"
    },
    {
      "done": false,
      "text": "New build installed on Aria's iPhone with the change. CHECK: build number and live verification on the phone-size simulator"
    }
  ],
  "artifacts": [],
  "deadline": "2026-12-10T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "A Studio Claude lane is already working on it (task proc_7c40250ecc45, brief ~/workspace/lane-briefs/issue-body-collapse.txt); no issue existed when the lane was dispatched, and Aria asked if an issue was made.",
    "Prior related work: JSON expanded app issue view fixed Dec 9, 2026 (nexus-office commit 8f5b33f, <details> block closed box tap open); this change collapses the whole body by default, which that fix did not do."
  ],
  "goal": "Opening an issue shows a collapsed body with the buttons and options visible, tap to expand to the full body.",
  "instruction": {
    "constraints": [
      "Verify on the live surface, not a recap"
    ],
    "deadline": "2026-12-10T12:00:00-08:00",
    "do_what": "Make the issue body a single collapsible component in the issue detail view, collapsed by default, tap to expand to the full body; keep the buttons and options visible on screen without scrolling past the body. Build, test on the phone-size simulator with the live server, and install the new build on Aria's iPhone the same way as Build 54.",
    "done_when": "Body starts collapsed, expands on tap, options visible without scrolling, and the new build is installed on Aria's iPhone.",
    "example": "Body starts collapsed, expands on tap, options visible without scrolling, and the new build is installed on Aria's iPhone.",
    "key_files": [
      "app/Shared/SummaryViews.swift",
      "app/Shared/GitHubActions.swift"
    ],
    "known_failure_modes": [
      "Lane reports are claims until re-checked live"
    ],
    "layer": 2,
    "needs_gui_session": "yes - building, signing, and installing the app on the iPhone needs a logged-in GUI session on the MacBook, the same way Build 54 was installed",
    "non_goals": [
      "Changing the issue body content itself"
    ],
    "note": "A Studio Claude lane is already working on this (task proc_7c40250ecc45, dispatched Dec 10, 2026, 00:57 PT); filed because Aria asked if an issue was made.",
    "prior_work": [
      "JSON expanded app issue view fixed Dec 9, 2026 (commit 8f5b33f)"
    ],
    "route": "Lane brief ~/workspace/lane-briefs/issue-body-collapse.txt; lane report lands at /tmp/issue-body-collapse-report-2026-12-10.md on the Studio.",
    "simplify": "Smallest change that makes Done when hold.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Aria asked for the whole issue body to become one collapsible component, collapsed by default, so she can see everything else on screen without scrolling through the massive body.",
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
        "source": "Main chat c9a881cd-2504-4f11-8d8a-6d475535e358, message 01a25f2b-30de-777c-abb7-490a48917e8a, Dec 10, 2026, 00:57:11 PST, voice call. SHA256 be5939922ee15067835cb10c366bd29be1709a8a67935539fa0b22eaf69ce439",
        "text": "Can you actually make it so that like when I open it and it shows like the issue body, instead of showing the full thing, like can you make the whole thing like collapsible because I have to like scroll through the massive thing to try and get to the bottom. So just make it collapsed and then like I can just click into it to like see the full thing but like don't give me the whole like description like the entire issue body like don't put it all there in the one place. Like make it one like one component so I can very easily just see everything else on the screen like all the other buttons and options."
      }
    ]
  },
  "title": "Issue body collapsible by default in the detail view"
}
```
<!-- /vaults.issue/v1 -->

</details>

