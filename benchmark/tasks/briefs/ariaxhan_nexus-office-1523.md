Owner: Nexus Office chat

## Goal
The finding is recorded as a design reference with its concrete application, and the verdict (adopt, adapt, or no change) is recorded with evidence the next time the relevant path is touched.

### Deadline
2026-12-18T10:00:00-08:00

## Acceptance
- [ ] The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.

## Layer 1 - Source record (verbatim)

Source: https://github.com/ariaxhan/nexus-office/issues/1523 (Research Digest / briefing reader)

> Finding: The Interactions API lets an agent change instructions or available tools mid-conversation without discarding the cached conversation prefix; changes are recorded as ordered steps, so the instruction history stays inspectable. Tool updates currently cover function tools, not MCP server tools. Concrete application: In a resumed runner session, change a permission mid-conversation and inspect both the trace and the actual attempted action, to confirm the permission change took effect on the resumed session rather than only on new turns.

Text SHA256: `47333d0fd50574ac722c84eb1d97e392fc188996aeb5d90ceae6f9250208ab1a`

## Layer 2 - Engineered instruction

### Do what
Record this finding as a design reference for the runner and eval work: In a resumed runner session, change a permission mid-conversation and inspect both the trace and the actual attempted action, to confirm the permission change took effect on the resumed session rather than only on new turns. Record the verdict (adopt, adapt, or no change) with the evidence, in this issue, so the next lane touching the relevant path can use it without re-reading the paper.

### Done when
The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.

### Non-goals
- Do not change the runner or the evals in this issue; this is a reference with a verdict.
- Do not adopt on the paper or announcement alone.

### Key files
- runner/agent.py (nexus-office; the resumed-session path this references)

### Constraints
- A preprint is not peer-reviewed; record its limits alongside the finding.
- The finding is a design input, not a defect; no action is required unless the relevant path is under revision.

### Prior work
- nexus-office #1523 (this record)
- Source: Google Interactions API preview, Dec 3, 2026.

### Route
Studio lane (research reference work).

### Simplify
Exempt. This is a reference; there is nothing to delete.

### Concrete example
Finding: The Interactions API lets an agent change instructions or available tools mid-conversation without discarding the cached conversation prefix; changes are recorded as ordered steps, so the instruction history stays inspectable. Tool updates currently cover function tools, not MCP server tools. After this work, a lane touching the relevant path reads this issue and finds the application and the verdict, not just the paper link.

### Known failure modes
- A reference filed without a verdict gets re-read from scratch every time; the verdict is the deliverable.

### Who can do it
lane

### Deadline
2026-12-18T10:00:00-08:00

## Interpretation
Every claim in the engineered instruction traces to the verbatim source record above or to a cited, verified record. Gaps are flagged, not filled; where the exact words are not on file the request is recorded as 'not on file'.

### Artifacts
- runner/agent.py (nexus-office; the resumed-session path this references)

### Evidence
- Source: Google Interactions API preview, Dec 3, 2026.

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
      "text": "The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue."
    }
  ],
  "artifacts": [
    "runner/agent.py (nexus-office; the resumed-session path this references)"
  ],
  "deadline": "2026-12-18T10:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Source: Google Interactions API preview, Dec 3, 2026."
  ],
  "goal": "The finding is recorded as a design reference with its concrete application, and the verdict (adopt, adapt, or no change) is recorded with evidence the next time the relevant path is touched.",
  "instruction": {
    "constraints": [
      "A preprint is not peer-reviewed; record its limits alongside the finding.",
      "The finding is a design input, not a defect; no action is required unless the relevant path is under revision."
    ],
    "deadline": "2026-12-18T10:00:00-08:00",
    "do_what": "Record this finding as a design reference for the runner and eval work: In a resumed runner session, change a permission mid-conversation and inspect both the trace and the actual attempted action, to confirm the permission change took effect on the resumed session rather than only on new turns. Record the verdict (adopt, adapt, or no change) with the evidence, in this issue, so the next lane touching the relevant path can use it without re-reading the paper.",
    "done_when": "The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.",
    "example": "Finding: The Interactions API lets an agent change instructions or available tools mid-conversation without discarding the cached conversation prefix; changes are recorded as ordered steps, so the instruction history stays inspectable. Tool updates currently cover function tools, not MCP server tools. After this work, a lane touching the relevant path reads this issue and finds the application and the verdict, not just the paper link.",
    "key_files": [
      "runner/agent.py (nexus-office; the resumed-session path this references)"
    ],
    "known_failure_modes": [
      "A reference filed without a verdict gets re-read from scratch every time; the verdict is the deliverable."
    ],
    "layer": 2,
    "non_goals": [
      "Do not change the runner or the evals in this issue; this is a reference with a verdict.",
      "Do not adopt on the paper or announcement alone."
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "nexus-office #1523 (this record)",
      "Source: Google Interactions API preview, Dec 3, 2026."
    ],
    "route": "Studio lane (research reference work).",
    "simplify": "Exempt. This is a reference; there is nothing to delete.",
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
        "source": "https://github.com/ariaxhan/nexus-office/issues/1523 (Research Digest / briefing reader)",
        "text": "Finding: The Interactions API lets an agent change instructions or available tools mid-conversation without discarding the cached conversation prefix; changes are recorded as ordered steps, so the instruction history stays inspectable. Tool updates currently cover function tools, not MCP server tools. Concrete application: In a resumed runner session, change a permission mid-conversation and inspect both the trace and the actual attempted action, to confirm the permission change took effect on the resumed session rather than only on new turns."
      }
    ]
  },
  "title": "Test a mid-conversation permission change in a resumed runner session (Interactions API finding). Done when the finding, its application and the verdict are recorded here."
}
```
<!-- /vaults.issue/v1 -->

</details>

