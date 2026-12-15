Owner: Nexus Office chat

## Goal
The runner repair path is mapped against Claude Ship's repair/approval split, and the verdict (adopt, adapt, or no change) is recorded with evidence.

### Deadline
2026-12-18T10:00:00-08:00

## Acceptance
- [ ] The repair path is mapped against Claude Ship's repair/approval split, with any repair-that-also-approves step named or confirmed absent; observation-mode behaviour of the runner approval gates is confirmed or the gap recorded; and the verdict (adopt, adapt, or no change) is recorded with evidence.

## Layer 1 - Source record (verbatim)

Source: Midday Pulse 2026-11-26 (com.nexus.midday-pulse@2026-11-26T20:00:07Z); https://claude.com/resources/articles/introducing-claude-ship

> Compare that separation with the runner's existing repair path before considering another tool: map the runner's repair steps against the approval gates: is there any step where the same component both repairs and approves/merges? Check whether approval policy is applied with an observation mode (log what would be approved/rejected) before it enforces. Adopt only what closes a real gap.

Text SHA256: `0ed43ad27b4b5333237b38bd1c4f849eb77fa1fd15d6a0de0fc8d4f36218c6f5`

## Layer 2 - Engineered instruction

### Do what
Compare Claude Ship's repair/approval separation with the runner's existing repair path: map the runner repair steps against the approval gates and name any step where the same component both repairs and approves or merges; confirm whether approval policy is applied with an observation mode before it enforces; and record the verdict (adopt, adapt, or no change) with the evidence.

### Done when
The repair path is mapped against Claude Ship's repair/approval split, with any repair-that-also-approves step named or confirmed absent; observation-mode behaviour of the runner approval gates is confirmed or the gap recorded; and the verdict (adopt, adapt, or no change) is recorded with evidence.

### Non-goals
- Do not adopt on the announcement alone; the announcement establishes intended behaviour, not evidence the reviews catch enough mistakes.
- Do not change the repair path in this issue; this is a comparison with a verdict.

### Key files
- runner/land.py (nexus-office; the runner repair/land path)
- runner/verify.py (nexus-office; verification)

### Constraints
- The announcement is not independent evidence; no adoption on it alone.

### Prior work
- nexus-office #1276 (this record)
- Anthropic's November 23 announcement of Claude Ship (https://claude.com/resources/articles/introducing-claude-ship): PR Steward fixes failed checks, conflicts, and review feedback, while a separate Claude Approvals component applies the repository approval policy; Steward is designed not to approve or merge.

### Route
Studio lane (eval work).

### Simplify
Exempt. This is a comparison; there is nothing to delete.

### Concrete example
Claude Ship splits PR Steward (fixes) from Claude Approvals (policy). After this work, the map names whether any runner step both repairs and approves, and the verdict says adopt, adapt, or no change.

### Known failure modes
- Adopting a tool on an announcement without checking whether our approval gates already separate repair from approval would add machinery for no gap.

### Who can do it
lane

### Deadline
2026-12-18T10:00:00-08:00

## Interpretation
Every claim in the engineered instruction traces to the verbatim source record above or to a cited, verified record. Gaps are flagged, not filled; where the exact words are not on file the request is recorded as 'not on file'.

### Artifacts
- runner/land.py (nexus-office; the runner repair/land path)
- runner/verify.py (nexus-office; verification)

### Evidence
- Source: Midday Pulse 2026-11-26; Anthropic Claude Ship announcement Nov 23, 2026.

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
      "text": "The repair path is mapped against Claude Ship's repair/approval split, with any repair-that-also-approves step named or confirmed absent; observation-mode behaviour of the runner approval gates is confirmed or the gap recorded; and the verdict (adopt, adapt, or no change) is recorded with evidence."
    }
  ],
  "artifacts": [
    "runner/land.py (nexus-office; the runner repair/land path)",
    "runner/verify.py (nexus-office; verification)"
  ],
  "deadline": "2026-12-18T10:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Source: Midday Pulse 2026-11-26; Anthropic Claude Ship announcement Nov 23, 2026."
  ],
  "goal": "The runner repair path is mapped against Claude Ship's repair/approval split, and the verdict (adopt, adapt, or no change) is recorded with evidence.",
  "instruction": {
    "constraints": [
      "The announcement is not independent evidence; no adoption on it alone."
    ],
    "deadline": "2026-12-18T10:00:00-08:00",
    "do_what": "Compare Claude Ship's repair/approval separation with the runner's existing repair path: map the runner repair steps against the approval gates and name any step where the same component both repairs and approves or merges; confirm whether approval policy is applied with an observation mode before it enforces; and record the verdict (adopt, adapt, or no change) with the evidence.",
    "done_when": "The repair path is mapped against Claude Ship's repair/approval split, with any repair-that-also-approves step named or confirmed absent; observation-mode behaviour of the runner approval gates is confirmed or the gap recorded; and the verdict (adopt, adapt, or no change) is recorded with evidence.",
    "example": "Claude Ship splits PR Steward (fixes) from Claude Approvals (policy). After this work, the map names whether any runner step both repairs and approves, and the verdict says adopt, adapt, or no change.",
    "key_files": [
      "runner/land.py (nexus-office; the runner repair/land path)",
      "runner/verify.py (nexus-office; verification)"
    ],
    "known_failure_modes": [
      "Adopting a tool on an announcement without checking whether our approval gates already separate repair from approval would add machinery for no gap."
    ],
    "layer": 2,
    "non_goals": [
      "Do not adopt on the announcement alone; the announcement establishes intended behaviour, not evidence the reviews catch enough mistakes.",
      "Do not change the repair path in this issue; this is a comparison with a verdict."
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "nexus-office #1276 (this record)",
      "Anthropic's November 23 announcement of Claude Ship (https://claude.com/resources/articles/introducing-claude-ship): PR Steward fixes failed checks, conflicts, and review feedback, while a separate Claude Approvals component applies the repository approval policy; Steward is designed not to approve or merge."
    ],
    "route": "Studio lane (eval work).",
    "simplify": "Exempt. This is a comparison; there is nothing to delete.",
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
        "source": "Midday Pulse 2026-11-26 (com.nexus.midday-pulse@2026-11-26T20:00:07Z); https://claude.com/resources/articles/introducing-claude-ship",
        "text": "Compare that separation with the runner's existing repair path before considering another tool: map the runner's repair steps against the approval gates: is there any step where the same component both repairs and approves/merges? Check whether approval policy is applied with an observation mode (log what would be approved/rejected) before it enforces. Adopt only what closes a real gap."
      }
    ]
  },
  "title": "Compare Claude Ship's repair/approval split with the runner repair path. Done when the mapping, the observation-mode finding and the adopt/adapt/no-change verdict are recorded with evidence."
}
```
<!-- /vaults.issue/v1 -->

</details>

