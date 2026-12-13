Owner: Nexus Office chat

## Goal
The finding is recorded as a design reference with its concrete application, and the verdict (adopt, adapt, or no change) is recorded with evidence the next time the relevant path is touched.

### Deadline
2026-12-18T10:00:00-08:00

## Acceptance
- [ ] The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.

## Layer 1 - Source record (verbatim)

Source: https://github.com/ariaxhan/nexus-office/issues/1484 (Research Digest / briefing reader)

> Finding: COS represents agent invocation, control flow, and information exchange as executable scripts, then uses execution traces to diagnose failures and regenerate coordination while retaining reviewed findings in a shared fact store; 89.65% on BrowseComp and 53.33% on FrontierScience-Research. Concrete application: The runner already treats coordination as code; the next time the runner coordination path is touched, keep coordination revisions as inspectable artifacts whose effects can be compared across attempts, diagnose failures from execution traces, and keep reviewed findings in a shared fact store rather than in per-attempt context.

Text SHA256: `7273c27a4b6662763b8ffe3eb7021def726e6aa1e62f6cfc7652e81cb68e44ff`

## Layer 2 - Engineered instruction

### Do what
Record this finding as a design reference for the runner and eval work: The runner already treats coordination as code; the next time the runner coordination path is touched, keep coordination revisions as inspectable artifacts whose effects can be compared across attempts, diagnose failures from execution traces, and keep reviewed findings in a shared fact store rather than in per-attempt context. Record the verdict (adopt, adapt, or no change) with the evidence, in this issue, so the next lane touching the relevant path can use it without re-reading the paper.

### Done when
The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.

### Non-goals
- Do not change the runner or the evals in this issue; this is a reference with a verdict.
- Do not adopt on the paper or announcement alone.

### Key files
- runner/loop.py (runner-sdk checkout; the coordination path this references)

### Constraints
- A preprint is not peer-reviewed; record its limits alongside the finding.
- The finding is a design input, not a defect; no action is required unless the relevant path is under revision.

### Prior work
- nexus-office #1484 (this record)
- Source: arXiv:2612.03504 (Code as Orchestration).

### Route
Studio lane (research reference work).

### Simplify
Exempt. This is a reference; there is nothing to delete.

### Concrete example
Finding: COS represents agent invocation, control flow, and information exchange as executable scripts, then uses execution traces to diagnose failures and regenerate coordination while retaining reviewed findings in a shared fact store; 89.65% on BrowseComp and 53.33% on FrontierScience-Research. After this work, a lane touching the relevant path reads this issue and finds the application and the verdict, not just the paper link.

### Known failure modes
- A reference filed without a verdict gets re-read from scratch every time; the verdict is the deliverable.

### Who can do it
lane

### Deadline
2026-12-18T10:00:00-08:00

## Interpretation
Every claim in the engineered instruction traces to the verbatim source record above or to a cited, verified record. Gaps are flagged, not filled; where the exact words are not on file the request is recorded as 'not on file'.

### Artifacts
- runner/loop.py (runner-sdk checkout; the coordination path this references)

### Evidence
- Source: arXiv:2612.03504 (Code as Orchestration).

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
    "runner/loop.py (runner-sdk checkout; the coordination path this references)"
  ],
  "deadline": "2026-12-18T10:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Source: arXiv:2612.03504 (Code as Orchestration)."
  ],
  "goal": "The finding is recorded as a design reference with its concrete application, and the verdict (adopt, adapt, or no change) is recorded with evidence the next time the relevant path is touched.",
  "instruction": {
    "constraints": [
      "A preprint is not peer-reviewed; record its limits alongside the finding.",
      "The finding is a design input, not a defect; no action is required unless the relevant path is under revision."
    ],
    "deadline": "2026-12-18T10:00:00-08:00",
    "do_what": "Record this finding as a design reference for the runner and eval work: The runner already treats coordination as code; the next time the runner coordination path is touched, keep coordination revisions as inspectable artifacts whose effects can be compared across attempts, diagnose failures from execution traces, and keep reviewed findings in a shared fact store rather than in per-attempt context. Record the verdict (adopt, adapt, or no change) with the evidence, in this issue, so the next lane touching the relevant path can use it without re-reading the paper.",
    "done_when": "The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.",
    "example": "Finding: COS represents agent invocation, control flow, and information exchange as executable scripts, then uses execution traces to diagnose failures and regenerate coordination while retaining reviewed findings in a shared fact store; 89.65% on BrowseComp and 53.33% on FrontierScience-Research. After this work, a lane touching the relevant path reads this issue and finds the application and the verdict, not just the paper link.",
    "key_files": [
      "runner/loop.py (runner-sdk checkout; the coordination path this references)"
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
      "nexus-office #1484 (this record)",
      "Source: arXiv:2612.03504 (Code as Orchestration)."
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
        "source": "https://github.com/ariaxhan/nexus-office/issues/1484 (Research Digest / briefing reader)",
        "text": "Finding: COS represents agent invocation, control flow, and information exchange as executable scripts, then uses execution traces to diagnose failures and regenerate coordination while retaining reviewed findings in a shared fact store; 89.65% on BrowseComp and 53.33% on FrontierScience-Research. Concrete application: The runner already treats coordination as code; the next time the runner coordination path is touched, keep coordination revisions as inspectable artifacts whose effects can be compared across attempts, diagnose failures from execution traces, and keep reviewed findings in a shared fact store rather than in per-attempt context."
      }
    ]
  },
  "title": "Record Code as Orchestration (arXiv:2612.03504) as a runner design reference. Done when the finding, its application and the adopt/adapt/no-change verdict are recorded here."
}
```
<!-- /vaults.issue/v1 -->

</details>

