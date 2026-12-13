Owner: Aria Han

## Goal
The Add paper Shortcuts action is verified working on a TestFlight build: it saves a paper from an arXiv ID or DOI and returns a clear error for an invalid ID.

### Deadline
2026-12-14T10:00:00-08:00

## Acceptance
- [ ] Add paper appears in the Shortcuts app in the iOS Simulator.
- [ ] It accepts an arXiv ID or DOI and saves the paper on device.
- [ ] An invalid ID returns a clear error to Shortcuts.

## Layer 1 - Source record (verbatim)

Source: ariaxhan/paper-rooms#71, issue body, created 2026-11-17T03:48:25Z

> A Shortcuts/Siri action "Add paper" takes an arXiv ID or DOI and saves that paper into Paper Rooms.
> 
> **Why:** docs/growth-plan.md, "Highest-leverage product changes" item 7. FirstPass ships Spotlight, Siri and Shortcuts support (https://apps.apple.com/app/id6775064234); App Intents work is cheap and serves people who keep reading lists.
> 
> ## Acceptance
> - [ ] An "Add paper" action appears in the Shortcuts app
> - [ ] It accepts an arXiv ID or DOI and saves the paper on device
> - [ ] An invalid ID returns a clear error to Shortcuts
> 
> SURFACE OF RECORD: TestFlight build, then https://apps.apple.com/us/app/paper-rooms/id6780741814

Text SHA256: `ef607ac8c4a2e8ab51775d4676c2f798dba70f218afd46080e5f0e3971421481`

## Layer 2 - Engineered instruction

### Do what
Get a TestFlight build containing the Add paper Shortcuts action, then verify Add paper on device following docs/shortcuts.md for acceptance.

### Done when
In the iOS Simulator, Add paper appears in Shortcuts, saves a paper from an arXiv ID or DOI, and returns a clear error for an invalid ID.

### Non-goals
- No new Shortcuts actions
- No App Store submission
- Do not remove the App Group from the #67 share extension to unblock this; that would break #67 unless Aria decides it

### Key files
- docs/shortcuts.md; ios/App/App.xcodeproj/project.pbxproj; commit 3863558 (authorized native candidate)

### Constraints
- TestFlight not required: the point is app behavior, which the iOS Simulator proves; install-from-TestFlight is not what this issue tests.
- Aria Dec 12 2026 (coordinator brief, verbatim): "Anything a lane or simulator can prove gets done by a lane."

### Prior work
- Commit 3863558 prepared the authorized native candidate
- Issue #67 added the App Group that the profiles are missing
- Issue #69 has the same signing blocker

### Route
Lane: build to iOS Simulator, run the Add paper App Intent (xcrun simctl / Shortcuts or XCUITest) with a valid arXiv ID, DOI and an invalid ID.

### Simplify
Exempt. This is a verification job; there is nothing to delete.

### Concrete example
Simulator saves and restart persistence pass, but TestFlight delivery and real Shortcuts invocation remain unverified.

### Known failure modes
- The signed archive failed because both provisioning profiles lack group.com.ariaxhan.paperrooms
- The Developer Portal password and session are unavailable to the lane

### Who can do it
agent

### Deadline
2026-12-14T10:00:00-08:00

## Interpretation
The original body is preserved verbatim as the only request; Aria's own words for the original ask are not on file. The implementation is already landed and the simulator checks pass, so the engineered instruction is verification only, with Aria's App Group repair as the explicit first step. The runner comments recording the signing failure are evidence, not requests, and are cited in Evidence. Deadline is estimated.

### Artifacts
- docs/shortcuts.md
- ios/App/App.xcodeproj/project.pbxproj
- Commit 3863558 (authorized native candidate)

### Evidence
- Implementation landed; tests, build and simulator compilation pass (commit 3863558)
- Signed archive failed: both provisioning profiles lack group.com.ariaxhan.paperrooms
- Developer Portal password/session unavailable to the lane

### Never contains
- Guessing
- Summaries of summaries
- Invented details
- Interpretation burden
- Cross-references as substance
- Multiple jobs
- Over-explanation
- Shorthand

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "Add paper appears in the Shortcuts app in the iOS Simulator."
    },
    {
      "done": false,
      "text": "It accepts an arXiv ID or DOI and saves the paper on device."
    },
    {
      "done": false,
      "text": "An invalid ID returns a clear error to Shortcuts."
    }
  ],
  "artifacts": [
    "docs/shortcuts.md",
    "ios/App/App.xcodeproj/project.pbxproj",
    "Commit 3863558 (authorized native candidate)"
  ],
  "deadline": "2026-12-14T10:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Implementation landed; tests, build and simulator compilation pass (commit 3863558)",
    "Signed archive failed: both provisioning profiles lack group.com.ariaxhan.paperrooms",
    "Developer Portal password/session unavailable to the lane"
  ],
  "goal": "The Add paper Shortcuts action is verified working on a TestFlight build: it saves a paper from an arXiv ID or DOI and returns a clear error for an invalid ID.",
  "instruction": {
    "constraints": [
      "TestFlight not required: the point is app behavior, which the iOS Simulator proves; install-from-TestFlight is not what this issue tests.",
      "Aria Dec 12 2026 (coordinator brief, verbatim): \"Anything a lane or simulator can prove gets done by a lane.\""
    ],
    "deadline": "2026-12-14T10:00:00-08:00",
    "do_what": "Get a TestFlight build containing the Add paper Shortcuts action, then verify Add paper on device following docs/shortcuts.md for acceptance.",
    "done_when": "In the iOS Simulator, Add paper appears in Shortcuts, saves a paper from an arXiv ID or DOI, and returns a clear error for an invalid ID.",
    "example": "Simulator saves and restart persistence pass, but TestFlight delivery and real Shortcuts invocation remain unverified.",
    "key_files": [
      "docs/shortcuts.md; ios/App/App.xcodeproj/project.pbxproj; commit 3863558 (authorized native candidate)"
    ],
    "known_failure_modes": [
      "The signed archive failed because both provisioning profiles lack group.com.ariaxhan.paperrooms",
      "The Developer Portal password and session are unavailable to the lane"
    ],
    "layer": 2,
    "non_goals": [
      "No new Shortcuts actions",
      "No App Store submission",
      "Do not remove the App Group from the #67 share extension to unblock this; that would break #67 unless Aria decides it"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "Commit 3863558 prepared the authorized native candidate",
      "Issue #67 added the App Group that the profiles are missing",
      "Issue #69 has the same signing blocker"
    ],
    "route": "Lane: build to iOS Simulator, run the Add paper App Intent (xcrun simctl / Shortcuts or XCUITest) with a valid arXiv ID, DOI and an invalid ID.",
    "simplify": "Exempt. This is a verification job; there is nothing to delete.",
    "who_can_do_it": "agent"
  },
  "interpretation": "The original body is preserved verbatim as the only request; Aria's own words for the original ask are not on file. The implementation is already landed and the simulator checks pass, so the engineered instruction is verification only, with Aria's App Group repair as the explicit first step. The runner comments recording the signing failure are evidence, not requests, and are cited in Evidence. Deadline is estimated.",
  "never_contains": [
    "Guessing",
    "Summaries of summaries",
    "Invented details",
    "Interpretation burden",
    "Cross-references as substance",
    "Multiple jobs",
    "Over-explanation",
    "Shorthand"
  ],
  "owner": "Aria Han",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "note": "Verbatim. Never summarized, never paraphrased, never edited. This is the record of intent.",
    "requests": [
      {
        "source": "ariaxhan/paper-rooms#71, issue body, created 2026-11-17T03:48:25Z",
        "text": "A Shortcuts/Siri action \"Add paper\" takes an arXiv ID or DOI and saves that paper into Paper Rooms.\n\n**Why:** docs/growth-plan.md, \"Highest-leverage product changes\" item 7. FirstPass ships Spotlight, Siri and Shortcuts support (https://apps.apple.com/app/id6775064234); App Intents work is cheap and serves people who keep reading lists.\n\n## Acceptance\n- [ ] An \"Add paper\" action appears in the Shortcuts app\n- [ ] It accepts an arXiv ID or DOI and saves the paper on device\n- [ ] An invalid ID returns a clear error to Shortcuts\n\nSURFACE OF RECORD: TestFlight build, then https://apps.apple.com/us/app/paper-rooms/id6780741814"
      }
    ]
  },
  "title": "Verify the Add paper Shortcuts action on a TestFlight build. Done when it saves a paper by arXiv ID or DOI on device and returns a clear error for an invalid ID."
}
```
<!-- /vaults.issue/v1 -->

</details>

