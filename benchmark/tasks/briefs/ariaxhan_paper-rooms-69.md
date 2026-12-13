Owner: Aria Han

## Goal
One-tap BibTeX, Markdown, and Obsidian export from a paper is verified working offline on iOS.

### Deadline
2026-12-14T10:00:00-08:00

## Acceptance
- [ ] The paper-view export menu offers BibTeX, Markdown, and Obsidian in the iOS Simulator.
- [ ] BibTeX output is valid and Markdown includes highlights and notes.
- [ ] Output shares through the iOS share sheet.
- [ ] No account or network is required (Simulator offline run).

## Layer 1 - Source record (verbatim)

Source: ariaxhan/paper-rooms#69, issue body, created 2026-11-17T03:48:23Z

> From any paper, one tap exports it with highlights as BibTeX, Markdown, or an Obsidian-ready note through the iOS share sheet.
> 
> **Why:** docs/growth-plan.md, "Highest-leverage product changes" item 4. Paperpile reviewers ask for BibTeX/Overleaf export (https://apps.apple.com/us/app/paperpile/id1187562736) and FirstPass charges for Markdown/Obsidian export (https://apps.apple.com/app/id6775064234). Paper Rooms already has export; this surfaces it on the paper view.
> 
> ## Acceptance
> - [ ] An export action on the paper view offers BibTeX, Markdown, and Obsidian
> - [ ] BibTeX output is valid and Markdown includes highlights and notes
> - [ ] Output is shared through the iOS share sheet
> - [ ] No account or network is required
> 
> SURFACE OF RECORD: TestFlight build, then https://apps.apple.com/us/app/paper-rooms/id6780741814

Text SHA256: `3a7b9714d32d5ab48aa49a68ff8f7790516926689ed3b33beb7a7f2bb47d531f`

## Layer 2 - Engineered instruction

### Do what
Get a TestFlight build of 1.3(11) containing the export feature, then verify all three export formats offline on iOS.

### Done when
In the iOS Simulator, offline: export menu offers BibTeX, Markdown, Obsidian; BibTeX valid; Markdown includes highlights and notes; output shares through the share sheet.

### Non-goals
- No new export formats
- No App Store submission
- Do not remove the App Group from the #67 share extension to unblock this unless Aria decides it

### Key files
- src/state/paper-export.ts; src/state/exchange.ts; src/ui/reader.ts; commit e3dfd77 (export with annotations in three formats)

### Constraints
- TestFlight not required: the point is app behavior, which the iOS Simulator proves; install-from-TestFlight is not what this issue tests.
- Aria Dec 12 2026 (coordinator brief, verbatim): "Anything a lane or simulator can prove gets done by a lane."

### Prior work
- Commit e3dfd77 landed the export source on origin/main
- Issue #67 added the App Group that the profiles are missing
- Issue #71 has the same signing blocker

### Route
Lane: build to iOS Simulator, export BibTeX/Markdown/Obsidian offline, validate BibTeX, screenshot the share sheet.

### Simplify
Exempt. This is a verification job; there is nothing to delete.

### Concrete example
On the simulator the paper-view menu shows BibTeX, Markdown, and Obsidian, and Markdown opens the iOS share sheet. Device verification is still missing.

### Known failure modes
- The TestFlight archive of 1.3(11) fails because the profiles for com.ariaxhan.paperrooms and com.ariaxhan.paperrooms.ShareExtension do not match the App Group

### Who can do it
agent

### Deadline
2026-12-14T10:00:00-08:00

## Interpretation
The original body is preserved verbatim as the only request; Aria's own words for the original ask are not on file. The source is already landed and works on the simulator, so the engineered instruction is verification only, with Aria's App Group repair as the explicit first step. The runner comments recording the signing failure are evidence, not requests, and are cited in Evidence. Deadline is estimated.

### Artifacts
- src/state/paper-export.ts
- src/state/exchange.ts
- src/ui/reader.ts
- Commit e3dfd77 (export with annotations in three formats)

### Evidence
- Source landed on origin/main; npm test and npm run build pass (commit e3dfd77)
- Simulator: paper-view menu shows BibTeX, Markdown, and Obsidian; Markdown opens the iOS share sheet
- TestFlight archive of 1.3(11) fails on the App Group profile mismatch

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
      "text": "The paper-view export menu offers BibTeX, Markdown, and Obsidian in the iOS Simulator."
    },
    {
      "done": false,
      "text": "BibTeX output is valid and Markdown includes highlights and notes."
    },
    {
      "done": false,
      "text": "Output shares through the iOS share sheet."
    },
    {
      "done": false,
      "text": "No account or network is required (Simulator offline run)."
    }
  ],
  "artifacts": [
    "src/state/paper-export.ts",
    "src/state/exchange.ts",
    "src/ui/reader.ts",
    "Commit e3dfd77 (export with annotations in three formats)"
  ],
  "deadline": "2026-12-14T10:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Source landed on origin/main; npm test and npm run build pass (commit e3dfd77)",
    "Simulator: paper-view menu shows BibTeX, Markdown, and Obsidian; Markdown opens the iOS share sheet",
    "TestFlight archive of 1.3(11) fails on the App Group profile mismatch"
  ],
  "goal": "One-tap BibTeX, Markdown, and Obsidian export from a paper is verified working offline on iOS.",
  "instruction": {
    "constraints": [
      "TestFlight not required: the point is app behavior, which the iOS Simulator proves; install-from-TestFlight is not what this issue tests.",
      "Aria Dec 12 2026 (coordinator brief, verbatim): \"Anything a lane or simulator can prove gets done by a lane.\""
    ],
    "deadline": "2026-12-14T10:00:00-08:00",
    "do_what": "Get a TestFlight build of 1.3(11) containing the export feature, then verify all three export formats offline on iOS.",
    "done_when": "In the iOS Simulator, offline: export menu offers BibTeX, Markdown, Obsidian; BibTeX valid; Markdown includes highlights and notes; output shares through the share sheet.",
    "example": "On the simulator the paper-view menu shows BibTeX, Markdown, and Obsidian, and Markdown opens the iOS share sheet. Device verification is still missing.",
    "key_files": [
      "src/state/paper-export.ts; src/state/exchange.ts; src/ui/reader.ts; commit e3dfd77 (export with annotations in three formats)"
    ],
    "known_failure_modes": [
      "The TestFlight archive of 1.3(11) fails because the profiles for com.ariaxhan.paperrooms and com.ariaxhan.paperrooms.ShareExtension do not match the App Group"
    ],
    "layer": 2,
    "non_goals": [
      "No new export formats",
      "No App Store submission",
      "Do not remove the App Group from the #67 share extension to unblock this unless Aria decides it"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "Commit e3dfd77 landed the export source on origin/main",
      "Issue #67 added the App Group that the profiles are missing",
      "Issue #71 has the same signing blocker"
    ],
    "route": "Lane: build to iOS Simulator, export BibTeX/Markdown/Obsidian offline, validate BibTeX, screenshot the share sheet.",
    "simplify": "Exempt. This is a verification job; there is nothing to delete.",
    "who_can_do_it": "agent"
  },
  "interpretation": "The original body is preserved verbatim as the only request; Aria's own words for the original ask are not on file. The source is already landed and works on the simulator, so the engineered instruction is verification only, with Aria's App Group repair as the explicit first step. The runner comments recording the signing failure are evidence, not requests, and are cited in Evidence. Deadline is estimated.",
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
        "source": "ariaxhan/paper-rooms#69, issue body, created 2026-11-17T03:48:23Z",
        "text": "From any paper, one tap exports it with highlights as BibTeX, Markdown, or an Obsidian-ready note through the iOS share sheet.\n\n**Why:** docs/growth-plan.md, \"Highest-leverage product changes\" item 4. Paperpile reviewers ask for BibTeX/Overleaf export (https://apps.apple.com/us/app/paperpile/id1187562736) and FirstPass charges for Markdown/Obsidian export (https://apps.apple.com/app/id6775064234). Paper Rooms already has export; this surfaces it on the paper view.\n\n## Acceptance\n- [ ] An export action on the paper view offers BibTeX, Markdown, and Obsidian\n- [ ] BibTeX output is valid and Markdown includes highlights and notes\n- [ ] Output is shared through the iOS share sheet\n- [ ] No account or network is required\n\nSURFACE OF RECORD: TestFlight build, then https://apps.apple.com/us/app/paper-rooms/id6780741814"
      }
    ]
  },
  "title": "Verify one-tap BibTeX, Markdown and Obsidian export on a TestFlight build. Done when all three formats export offline on iOS with valid BibTeX and highlights and notes in Markdown."
}
```
<!-- /vaults.issue/v1 -->

</details>

