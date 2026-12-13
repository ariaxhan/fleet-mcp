Owner: Nexus Office chat

## Goal
The finding is recorded as a design reference with its concrete application, and the verdict (adopt, adapt, or no change) is recorded with evidence the next time the relevant path is touched.

### Deadline
2026-12-18T10:00:00-08:00

## Acceptance
- [ ] The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.

## Layer 1 - Source record (verbatim)

Source: https://github.com/ariaxhan/nexus-office/issues/1520 (Research Digest / briefing reader)

> Finding: Agents produced better combined scores while still failing individual requirements; the video-generation example improved speed throughout the hidden test set but missed image-quality thresholds, so averaging concealed the thing that needed preserving. Concrete application: Verification-by-execution evals should require per-requirement acceptance: a patch that improves the aggregate while missing any single required metric fails, and never treat an averaged or combined score as the pass criterion. When adopting a benchmark, state what the test leaves out (here, circuit-size cost).

Text SHA256: `77f218519870e867aa8299e17807e62a81097a631006b05b920c8443ce03cc81`

## Layer 2 - Engineered instruction

### Do what
Record this finding as a design reference for the runner and eval work: Verification-by-execution evals should require per-requirement acceptance: a patch that improves the aggregate while missing any single required metric fails, and never treat an averaged or combined score as the pass criterion. When adopting a benchmark, state what the test leaves out (here, circuit-size cost). Record the verdict (adopt, adapt, or no change) with the evidence, in this issue, so the next lane touching the relevant path can use it without re-reading the paper.

### Done when
The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.

### Non-goals
- Do not change the runner or the evals in this issue; this is a reference with a verdict.
- Do not adopt on the paper or announcement alone.

### Key files
- runner/verify.py (nexus-office; the verification path this references)

### Constraints
- A preprint is not peer-reviewed; record its limits alongside the finding.
- The finding is a design input, not a defect; no action is required unless the relevant path is under revision.

### Prior work
- nexus-office #1520 (this record)
- Source: arXiv:2610.29932 (FrontierCS 2).

### Route
Studio lane (research reference work).

### Simplify
Exempt. This is a reference; there is nothing to delete.

### Concrete example
Finding: Agents produced better combined scores while still failing individual requirements; the video-generation example improved speed throughout the hidden test set but missed image-quality thresholds, so averaging concealed the thing that needed preserving. After this work, a lane touching the relevant path reads this issue and finds the application and the verdict, not just the paper link.

### Known failure modes
- A reference filed without a verdict gets re-read from scratch every time; the verdict is the deliverable.

### Who can do it
lane

### Deadline
2026-12-18T10:00:00-08:00

## Interpretation
Every claim in the engineered instruction traces to the verbatim source record above or to a cited, verified record. Gaps are flagged, not filled; where the exact words are not on file the request is recorded as 'not on file'.

### Artifacts
- runner/verify.py (nexus-office; the verification path this references)

### Evidence
- Source: arXiv:2610.29932 (FrontierCS 2).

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
    "runner/verify.py (nexus-office; the verification path this references)"
  ],
  "deadline": "2026-12-18T10:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Source: arXiv:2610.29932 (FrontierCS 2)."
  ],
  "goal": "The finding is recorded as a design reference with its concrete application, and the verdict (adopt, adapt, or no change) is recorded with evidence the next time the relevant path is touched.",
  "instruction": {
    "constraints": [
      "A preprint is not peer-reviewed; record its limits alongside the finding.",
      "The finding is a design input, not a defect; no action is required unless the relevant path is under revision."
    ],
    "deadline": "2026-12-18T10:00:00-08:00",
    "do_what": "Record this finding as a design reference for the runner and eval work: Verification-by-execution evals should require per-requirement acceptance: a patch that improves the aggregate while missing any single required metric fails, and never treat an averaged or combined score as the pass criterion. When adopting a benchmark, state what the test leaves out (here, circuit-size cost). Record the verdict (adopt, adapt, or no change) with the evidence, in this issue, so the next lane touching the relevant path can use it without re-reading the paper.",
    "done_when": "The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.",
    "example": "Finding: Agents produced better combined scores while still failing individual requirements; the video-generation example improved speed throughout the hidden test set but missed image-quality thresholds, so averaging concealed the thing that needed preserving. After this work, a lane touching the relevant path reads this issue and finds the application and the verdict, not just the paper link.",
    "key_files": [
      "runner/verify.py (nexus-office; the verification path this references)"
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
      "nexus-office #1520 (this record)",
      "Source: arXiv:2610.29932 (FrontierCS 2)."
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
        "source": "https://github.com/ariaxhan/nexus-office/issues/1520 (Research Digest / briefing reader)",
        "text": "Finding: Agents produced better combined scores while still failing individual requirements; the video-generation example improved speed throughout the hidden test set but missed image-quality thresholds, so averaging concealed the thing that needed preserving. Concrete application: Verification-by-execution evals should require per-requirement acceptance: a patch that improves the aggregate while missing any single required metric fails, and never treat an averaged or combined score as the pass criterion. When adopting a benchmark, state what the test leaves out (here, circuit-size cost)."
      }
    ]
  },
  "title": "Record FrontierCS 2 per-requirement acceptance as an eval design reference. Done when the finding, its application and the adopt/adapt/no-change verdict are recorded here."
}
```
<!-- /vaults.issue/v1 -->

</details>

