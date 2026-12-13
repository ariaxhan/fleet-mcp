Owner: Aria Han

## Goal
Sharing an arXiv or DOI link from Safari opens that paper in the Paper Rooms reading room on iPhone and iPad.

### Deadline
2026-12-14T10:00:00-08:00

## Acceptance
- [ ] Paper Rooms appears in the iOS share sheet for URLs in the iOS Simulator.
- [ ] Sharing an arXiv or DOI URL from Safari opens it in the reading room.
- [ ] Unsupported URLs show the circulation desk's honest error.
- [ ] Verified in iPhone and iPad Simulators (screenshots attached).

## Layer 1 - Source record (verbatim)

Source: ariaxhan/paper-rooms#67, issue body, created 2026-11-17T03:39:27Z

> Sharing an arXiv or DOI link from Safari (or any app) opens that paper straight in the Paper Rooms reading room.
> 
> **Why:** docs/growth-plan.md, "Highest-leverage product changes" item 1. The most common Zotero iOS complaint is adding a reference from a browser (https://apps.apple.com/us/app/id1513554812); today a user must paste into the circulation desk.
> 
> ## Acceptance
> - [ ] Paper Rooms appears in the iOS share sheet for URLs
> - [ ] Sharing an arXiv or DOI URL from Safari opens it in the reading room
> - [ ] Unsupported URLs show the circulation desk's honest error
> - [ ] Works on a TestFlight build on iPhone and iPad
> 
> SURFACE OF RECORD: TestFlight build, then the App Store listing https://apps.apple.com/us/app/paper-rooms/id6780741814

Text SHA256: `55333d45a4b58d0d3327c1dd6c77c5a31bb6df0889a0140f1eb819e708eeeeb2`

## Layer 2 - Engineered instruction

### Do what
Get a TestFlight build containing the share extension, then verify the share-sheet handoff on iPhone and iPad following docs/share-sheet.md.

### Done when
In iPhone and iPad Simulators: Paper Rooms appears in the share sheet for URLs; arXiv/DOI URLs from Safari open in the reading room; unsupported URLs show the circulation desk's honest error.

### Non-goals
- No App Store submission
- Automatic launch is not part of this job; the documented manual-open handoff is the bar

### Key files
- src/share-inbox.ts; docs/share-sheet.md; commit 198eaf3 (durable URL share-sheet handoff)

### Constraints
- Signing profiles must carry the App Group group.com.ariaxhan.paperrooms
- TestFlight not required: the point is app behavior, which the iOS Simulator proves; install-from-TestFlight is not what this issue tests.
- Aria Dec 12 2026 (coordinator brief, verbatim): "Anything a lane or simulator can prove gets done by a lane."

### Prior work
- Commit 198eaf3 landed the durable URL share-sheet handoff. docs/share-sheet.md records the native handoff proof
- Issues #69 and #71 wait on the same App Group repair this issue needs

### Route
Lane: build to iOS Simulator (iPhone and iPad), drive Safari share via xcrun simctl, screenshot arXiv/DOI and unsupported-URL outcomes; App Group capability via the ASC API key in _meta/keys.

### Simplify
Exempt. This is a verification job; there is nothing to delete.

### Concrete example
Tests, build, and iPhone and iPad simulator inbox handoffs pass. Safari share-sheet selection and automatic opening remain unmet.

### Known failure modes
- Both signing profiles lack group.com.ariaxhan.paperrooms, which prevents the TestFlight upload
- Apple Developer portal authentication is unavailable to the lane

### Who can do it
agent

### Deadline
2026-12-14T10:00:00-08:00

## Interpretation
The original body is preserved verbatim as the only request; Aria's own words for the original ask are not on file. The handoff is already landed and passes on the simulator, so the engineered instruction is verification only, with Aria's App Group repair and upload authorization as explicit first steps. This issue is the central blocker for #69 and #71, which share its signing repair. Deadline is estimated.

### Artifacts
- src/share-inbox.ts
- docs/share-sheet.md
- Commit 198eaf3 (durable URL share-sheet handoff)

### Evidence
- Durable URL share-sheet handoff landed (commit 198eaf3)
- Tests/build and iPhone/iPad simulator inbox handoffs pass
- Both signing profiles lack group.com.ariaxhan.paperrooms; TestFlight upload blocked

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
      "text": "Paper Rooms appears in the iOS share sheet for URLs in the iOS Simulator."
    },
    {
      "done": false,
      "text": "Sharing an arXiv or DOI URL from Safari opens it in the reading room."
    },
    {
      "done": false,
      "text": "Unsupported URLs show the circulation desk's honest error."
    },
    {
      "done": false,
      "text": "Verified in iPhone and iPad Simulators (screenshots attached)."
    }
  ],
  "artifacts": [
    "src/share-inbox.ts",
    "docs/share-sheet.md",
    "Commit 198eaf3 (durable URL share-sheet handoff)"
  ],
  "deadline": "2026-12-14T10:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Durable URL share-sheet handoff landed (commit 198eaf3)",
    "Tests/build and iPhone/iPad simulator inbox handoffs pass",
    "Both signing profiles lack group.com.ariaxhan.paperrooms; TestFlight upload blocked"
  ],
  "goal": "Sharing an arXiv or DOI link from Safari opens that paper in the Paper Rooms reading room on iPhone and iPad.",
  "instruction": {
    "constraints": [
      "Signing profiles must carry the App Group group.com.ariaxhan.paperrooms",
      "TestFlight not required: the point is app behavior, which the iOS Simulator proves; install-from-TestFlight is not what this issue tests.",
      "Aria Dec 12 2026 (coordinator brief, verbatim): \"Anything a lane or simulator can prove gets done by a lane.\""
    ],
    "deadline": "2026-12-14T10:00:00-08:00",
    "do_what": "Get a TestFlight build containing the share extension, then verify the share-sheet handoff on iPhone and iPad following docs/share-sheet.md.",
    "done_when": "In iPhone and iPad Simulators: Paper Rooms appears in the share sheet for URLs; arXiv/DOI URLs from Safari open in the reading room; unsupported URLs show the circulation desk's honest error.",
    "example": "Tests, build, and iPhone and iPad simulator inbox handoffs pass. Safari share-sheet selection and automatic opening remain unmet.",
    "key_files": [
      "src/share-inbox.ts; docs/share-sheet.md; commit 198eaf3 (durable URL share-sheet handoff)"
    ],
    "known_failure_modes": [
      "Both signing profiles lack group.com.ariaxhan.paperrooms, which prevents the TestFlight upload",
      "Apple Developer portal authentication is unavailable to the lane"
    ],
    "layer": 2,
    "non_goals": [
      "No App Store submission",
      "Automatic launch is not part of this job; the documented manual-open handoff is the bar"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "Commit 198eaf3 landed the durable URL share-sheet handoff. docs/share-sheet.md records the native handoff proof",
      "Issues #69 and #71 wait on the same App Group repair this issue needs"
    ],
    "route": "Lane: build to iOS Simulator (iPhone and iPad), drive Safari share via xcrun simctl, screenshot arXiv/DOI and unsupported-URL outcomes; App Group capability via the ASC API key in _meta/keys.",
    "simplify": "Exempt. This is a verification job; there is nothing to delete.",
    "who_can_do_it": "agent"
  },
  "interpretation": "The original body is preserved verbatim as the only request; Aria's own words for the original ask are not on file. The handoff is already landed and passes on the simulator, so the engineered instruction is verification only, with Aria's App Group repair and upload authorization as explicit first steps. This issue is the central blocker for #69 and #71, which share its signing repair. Deadline is estimated.",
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
        "source": "ariaxhan/paper-rooms#67, issue body, created 2026-11-17T03:39:27Z",
        "text": "Sharing an arXiv or DOI link from Safari (or any app) opens that paper straight in the Paper Rooms reading room.\n\n**Why:** docs/growth-plan.md, \"Highest-leverage product changes\" item 1. The most common Zotero iOS complaint is adding a reference from a browser (https://apps.apple.com/us/app/id1513554812); today a user must paste into the circulation desk.\n\n## Acceptance\n- [ ] Paper Rooms appears in the iOS share sheet for URLs\n- [ ] Sharing an arXiv or DOI URL from Safari opens it in the reading room\n- [ ] Unsupported URLs show the circulation desk's honest error\n- [ ] Works on a TestFlight build on iPhone and iPad\n\nSURFACE OF RECORD: TestFlight build, then the App Store listing https://apps.apple.com/us/app/paper-rooms/id6780741814"
      }
    ]
  },
  "title": "Verify the Share Sheet extension on a TestFlight build. Done when Paper Rooms appears in the iOS share sheet, arXiv and DOI URLs open in the reading room and unsupported URLs show the circulation notice."
}
```
<!-- /vaults.issue/v1 -->

</details>

