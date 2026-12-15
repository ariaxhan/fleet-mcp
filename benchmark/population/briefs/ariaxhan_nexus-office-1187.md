Owner: Nexus Office chat

## Goal
The restaurant membership research is delivered as a written recommendation with sources, and the B1 reservation issue is tracked in its own issue.

## Deadline
2026-12-10T12:00:00-08:00

## Dependencies
nexus-office #1187 (this record)
Runner hold comment Nov 20, 2026: membership recommendation landed; 68 tests passed; B1 waits on the missing site URL.

## Acceptance
- [ ] The membership recommendation is delivered as a written recommendation with sources and reported to main via the file inbox, and the B1 diagnosis lives in its own new issue.

## Layer 1 - Source record (verbatim)

Source: Family transcript 2026-11-19 evening, via https://github.com/ariaxhan/nexus-office/issues/1187

> Restaurant membership system research (Dad's question to Aria): paid annual membership (about 25 dollars a year) giving members 7-8 dollars off per visit; how should the card work: physical plastic card vs phone wallet (Apple Wallet / Android), how it is recognized at the register (POS integration, Clover add-ons, RFID / magnetic / barcode), per-use costs, build vs buy. Deliver a researched recommendation with concrete options and costs.

Text SHA256: `24cc76cd036c073653e736da6f243dbbda29a077c434eb30988437e0c77e031b`

## Layer 2 - Engineered instruction

### Do what
Deliver the restaurant membership research as a written recommendation (card form, POS path, costs) with sources, report it to main via the file inbox for Aria, and move the B1 reservation diagnosis to its own new issue so this parent can close.

### Done when
The membership recommendation is delivered as a written recommendation with sources and reported to main via the file inbox, and the B1 diagnosis lives in its own new issue.

### Non-goals
- Do not duplicate the our4cuts Appreciation Night work; it was already answered by main on 2026-11-19 evening.
- Do not diagnose B1 here; it moves to its own issue.

### Key files
- /home/hatch/workspace/transcripts/2026-11-19-family-membership-transcript.md (VM; reachable from the Studio via ssh muse)

### Constraints
- The B1 site URL is not on record; do not guess it.
- The our4cuts Appreciation Night question is already answered (logo and cover applied and verified live; standby sizing fixed 2026-11-19 evening).

### Prior work
- nexus-office #1187 (this record)
- Runner hold comment Nov 20, 2026: membership recommendation landed; 68 tests passed; B1 waits on the missing site URL.

### Route
Studio lane; the membership work already landed, so this is a close-out with the B1 split.

### Simplify
Split the two jobs: membership stays here and closes; B1 diagnosis becomes its own new issue.

### Concrete example
The transcript asked two things: a membership system recommendation and a B1 reservation diagnosis. The recommendation landed with 68 tests passing. After this work, this issue closes as the membership record and B1 has its own issue.

### Known failure modes
- Closing this parent without creating the B1 issue would lose the B1 diagnosis entirely.

### Who can do it
lane

## Interpretation
Every claim in the engineered instruction traces to the verbatim source record above or to a cited, verified record. Gaps are flagged, not filled; where the exact words are not on file the request is recorded as 'not on file'.

### Artifacts
- /home/hatch/workspace/transcripts/2026-11-19-family-membership-transcript.md (VM; reachable from the Studio via ssh muse)

### Evidence
- Runner hold comment Nov 20, 2026: membership recommendation landed; 68 tests passed; main/Aria file-inbox handoff recorded.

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
      "text": "The membership recommendation is delivered as a written recommendation with sources and reported to main via the file inbox, and the B1 diagnosis lives in its own new issue."
    }
  ],
  "artifacts": [
    "/home/hatch/workspace/transcripts/2026-11-19-family-membership-transcript.md (VM; reachable from the Studio via ssh muse)"
  ],
  "deadline": "2026-12-10T12:00:00-08:00",
  "dependencies": [
    "nexus-office #1187 (this record)",
    "Runner hold comment Nov 20, 2026: membership recommendation landed; 68 tests passed; B1 waits on the missing site URL."
  ],
  "evidence": [
    "Runner hold comment Nov 20, 2026: membership recommendation landed; 68 tests passed; main/Aria file-inbox handoff recorded."
  ],
  "goal": "The restaurant membership research is delivered as a written recommendation with sources, and the B1 reservation issue is tracked in its own issue.",
  "instruction": {
    "constraints": [
      "The B1 site URL is not on record; do not guess it.",
      "The our4cuts Appreciation Night question is already answered (logo and cover applied and verified live; standby sizing fixed 2026-11-19 evening)."
    ],
    "deadline": "2026-12-10T12:00:00-08:00",
    "do_what": "Deliver the restaurant membership research as a written recommendation (card form, POS path, costs) with sources, report it to main via the file inbox for Aria, and move the B1 reservation diagnosis to its own new issue so this parent can close.",
    "done_when": "The membership recommendation is delivered as a written recommendation with sources and reported to main via the file inbox, and the B1 diagnosis lives in its own new issue.",
    "example": "The transcript asked two things: a membership system recommendation and a B1 reservation diagnosis. The recommendation landed with 68 tests passing. After this work, this issue closes as the membership record and B1 has its own issue.",
    "key_files": [
      "/home/hatch/workspace/transcripts/2026-11-19-family-membership-transcript.md (VM; reachable from the Studio via ssh muse)"
    ],
    "known_failure_modes": [
      "Closing this parent without creating the B1 issue would lose the B1 diagnosis entirely."
    ],
    "layer": 2,
    "non_goals": [
      "Do not duplicate the our4cuts Appreciation Night work; it was already answered by main on 2026-11-19 evening.",
      "Do not diagnose B1 here; it moves to its own issue."
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "nexus-office #1187 (this record)",
      "Runner hold comment Nov 20, 2026: membership recommendation landed; 68 tests passed; B1 waits on the missing site URL."
    ],
    "route": "Studio lane; the membership work already landed, so this is a close-out with the B1 split.",
    "simplify": "Split the two jobs: membership stays here and closes; B1 diagnosis becomes its own new issue.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Every claim in the engineered instruction traces to the verbatim source record above or to a cited, verified record. Gaps are flagged, not filled; where the exact words are not on file the request is recorded as 'not on file'.",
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
  "owner": "Nexus Office chat",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "note": "Verbatim. Never summarized, never paraphrased, never edited. This is the record of intent.",
    "requests": [
      {
        "source": "Family transcript 2026-11-19 evening, via https://github.com/ariaxhan/nexus-office/issues/1187",
        "text": "Restaurant membership system research (Dad's question to Aria): paid annual membership (about 25 dollars a year) giving members 7-8 dollars off per visit; how should the card work: physical plastic card vs phone wallet (Apple Wallet / Android), how it is recognized at the register (POS integration, Clover add-ons, RFID / magnetic / barcode), per-use costs, build vs buy. Deliver a researched recommendation with concrete options and costs."
      }
    ]
  },
  "title": "Process family transcript 2026-11-19: restaurant membership research + B1 reservations"
}
```
<!-- /vaults.issue/v1 -->

</details>
