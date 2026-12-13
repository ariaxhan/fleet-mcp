Owner: Nexus Office chat

## Goal
The finding is recorded as a design reference with its concrete application, and the verdict (adopt, adapt, or no change) is recorded with evidence the next time the relevant path is touched.

### Deadline
2026-12-18T10:00:00-08:00

## Dependencies
nexus-office #1524 (this record)
Source: arXiv:2612.00080v1 (Where Should the Supervisor of an LLM Agent Sit?).

## Acceptance
- [ ] The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.

## Layer 1 - Source record (verbatim)

Source: https://github.com/ariaxhan/nexus-office/issues/1524 (Research Digest / briefing reader)

> Finding: An independent supervisor reduced attack success from 86% to 22%, but safe task completion fell to 8%; requiring checkable evidence for blocks raised completion to 77% on that harness. The improvement did not transfer to AgentDojo, and cancelling unsupported blocks requires upstream permission enforcement because the cancellation mechanism fails open. Concrete application: For fleet supervisor/reviewer evals: report successful authorized work alongside prevented attacks; require checkable evidence before a supervisor block counts as a win; audit the cancellation path so a block the supervisor cannot justify does not fail open into silent execution or silent refusal.

Text SHA256: `72aa05e28421613d0ed84f5e2335bf06c02ba3ca44a9850d62d8255ac122266a`

## Layer 2 - Engineered instruction

### Do what
Record this finding as a design reference for the runner and eval work: For fleet supervisor/reviewer evals: report successful authorized work alongside prevented attacks; require checkable evidence before a supervisor block counts as a win; audit the cancellation path so a block the supervisor cannot justify does not fail open into silent execution or silent refusal. Record the verdict (adopt, adapt, or no change) with the evidence, in this issue, so the next lane touching the relevant path can use it without re-reading the paper.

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
- nexus-office #1524 (this record)
- Source: arXiv:2612.00080v1 (Where Should the Supervisor of an LLM Agent Sit?).

### Route
Studio lane (research reference work).

### Simplify
Exempt. This is a reference; there is nothing to delete.

### Concrete example
Finding: An independent supervisor reduced attack success from 86% to 22%, but safe task completion fell to 8%; requiring checkable evidence for blocks raised completion to 77% on that harness. The improvement did not transfer to AgentDojo, and cancelling unsupported blocks requires upstream permission enforcement because the cancellation mechanism fails open. After this work, a lane touching the relevant path reads this issue and finds the application and the verdict, not just the paper link.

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
- Source: arXiv:2612.00080v1 (Where Should the Supervisor of an LLM Agent Sit?).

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
  "dependencies": [
    "nexus-office #1524 (this record)",
    "Source: arXiv:2612.00080v1 (Where Should the Supervisor of an LLM Agent Sit?)."
  ],
  "evidence": [
    "Source: arXiv:2612.00080v1 (Where Should the Supervisor of an LLM Agent Sit?)."
  ],
  "goal": "The finding is recorded as a design reference with its concrete application, and the verdict (adopt, adapt, or no change) is recorded with evidence the next time the relevant path is touched.",
  "instruction": {
    "constraints": [
      "A preprint is not peer-reviewed; record its limits alongside the finding.",
      "The finding is a design input, not a defect; no action is required unless the relevant path is under revision."
    ],
    "deadline": "2026-12-18T10:00:00-08:00",
    "do_what": "Record this finding as a design reference for the runner and eval work: For fleet supervisor/reviewer evals: report successful authorized work alongside prevented attacks; require checkable evidence before a supervisor block counts as a win; audit the cancellation path so a block the supervisor cannot justify does not fail open into silent execution or silent refusal. Record the verdict (adopt, adapt, or no change) with the evidence, in this issue, so the next lane touching the relevant path can use it without re-reading the paper.",
    "done_when": "The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.",
    "example": "Finding: An independent supervisor reduced attack success from 86% to 22%, but safe task completion fell to 8%; requiring checkable evidence for blocks raised completion to 77% on that harness. The improvement did not transfer to AgentDojo, and cancelling unsupported blocks requires upstream permission enforcement because the cancellation mechanism fails open. After this work, a lane touching the relevant path reads this issue and finds the application and the verdict, not just the paper link.",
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
      "nexus-office #1524 (this record)",
      "Source: arXiv:2612.00080v1 (Where Should the Supervisor of an LLM Agent Sit?)."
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
        "source": "https://github.com/ariaxhan/nexus-office/issues/1524 (Research Digest / briefing reader)",
        "text": "Finding: An independent supervisor reduced attack success from 86% to 22%, but safe task completion fell to 8%; requiring checkable evidence for blocks raised completion to 77% on that harness. The improvement did not transfer to AgentDojo, and cancelling unsupported blocks requires upstream permission enforcement because the cancellation mechanism fails open. Concrete application: For fleet supervisor/reviewer evals: report successful authorized work alongside prevented attacks; require checkable evidence before a supervisor block counts as a win; audit the cancellation path so a block the supervisor cannot justify does not fail open into silent execution or silent refusal."
      }
    ]
  },
  "title": "Supervisor placement: measure authorized-work completion alongside attack prevention (arXiv:2612.00080v1)"
}
```
<!-- /vaults.issue/v1 -->

</details>

