Owner: Nexus Office chat

## Goal
World news contains substantive explanations and developing headlines without a separate weather tab, verified live on the phone.

### Deadline
2026-12-10T12:00:00-08:00

## Acceptance
- [ ] Live phone News shows substantial event explanations and opens attributed reporting, and the focused checks pass.

## Layer 1 - Source record (verbatim)

Source: Current Office chat request relayed verbatim under “Aria asks” on 2026-12-07; original native message ID not provided. Current conversation is the available first-party relay.

> the weather does not need to be a separate tab. just remove it entirely it doesn’t matter. if there are important weather events that should surface naturally in the digest. verify it covers breaking news and headlines aggressively so i am up to date on whats going on in the world. also check the news display overall again its still weird the summaries are too short. review the output and see how we can tweak/improve it. probably need to prompt the model better. can we actually run some tests on different prompts w the same info + model to see which prompts work best?

Text SHA256: `7f33ca074ea27c91c195feca48254355079df65b05dd7d95392a1f345f3abde0`

## Layer 2 - Engineered instruction

### Do what
Finish the news work: verify live on the phone that News shows substantial event explanations and opens attributed reporting, with the focused checks passing; the weather tab removal, headline survival, and prompt comparison are already done.

### Done when
Live phone News shows substantial event explanations and opens attributed reporting, and the focused checks pass.

### Non-goals
- Do not bring back a weather tab; important weather appears as attributed news only.
- Do not let internal work digests crowd News.

### Key files
- Office news and weather code (client/serve.py and the Mac app in nexus-office)

### Constraints
- Verification is live on the phone, not from a report.
- A live Office chat Codex session (pid 45141) was mid-edit on the same news/weather files and running the prompt comparison; do not edit the same files concurrently without coordinating with it.

### Prior work
- nexus-office #1525 (this record)
- Acceptance already checked: weather tab absent from phone and native shell; developing headlines survive incomplete perspective coverage; same-input same-model prompt comparison retained raw outputs and the selected output was reviewed.
- Runner hold comment Dec 7, 2026: waits on the live Office chat Codex session mid-edit on the same files.

### Route
Studio lane; live phone verification at the end.

### Simplify
Delete the weather navigation and refresh; the removal is already done, this job deletes nothing further.

### Concrete example
The weather tab is already absent from the phone and native shell. After this work, live phone News shows a developing headline with a substantial explanation that opens attributed reporting.

### Known failure modes
- Verifying from a screenshot of a stale build instead of the live phone would pass a fix that is not live.

### Who can do it
lane

### Deadline
2026-12-10T12:00:00-08:00

## Interpretation
Every claim in the engineered instruction traces to the verbatim source record above or to a cited, verified record. Gaps are flagged, not filled; where the exact words are not on file the request is recorded as 'not on file'.

### Artifacts
- Office news and weather code (client/serve.py and the Mac app in nexus-office)

### Evidence
- Runner hold comment Dec 7, 2026: waits on the live Office chat Codex session (pid 45141) mid-edit on the same news/weather files.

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
      "text": "Live phone News shows substantial event explanations and opens attributed reporting, and the focused checks pass."
    }
  ],
  "artifacts": [
    "Office news and weather code (client/serve.py and the Mac app in nexus-office)"
  ],
  "deadline": "2026-12-10T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Runner hold comment Dec 7, 2026: waits on the live Office chat Codex session (pid 45141) mid-edit on the same news/weather files."
  ],
  "goal": "World news contains substantive explanations and developing headlines without a separate weather tab, verified live on the phone.",
  "instruction": {
    "constraints": [
      "Verification is live on the phone, not from a report.",
      "A live Office chat Codex session (pid 45141) was mid-edit on the same news/weather files and running the prompt comparison; do not edit the same files concurrently without coordinating with it."
    ],
    "deadline": "2026-12-10T12:00:00-08:00",
    "do_what": "Finish the news work: verify live on the phone that News shows substantial event explanations and opens attributed reporting, with the focused checks passing; the weather tab removal, headline survival, and prompt comparison are already done.",
    "done_when": "Live phone News shows substantial event explanations and opens attributed reporting, and the focused checks pass.",
    "example": "The weather tab is already absent from the phone and native shell. After this work, live phone News shows a developing headline with a substantial explanation that opens attributed reporting.",
    "key_files": [
      "Office news and weather code (client/serve.py and the Mac app in nexus-office)"
    ],
    "known_failure_modes": [
      "Verifying from a screenshot of a stale build instead of the live phone would pass a fix that is not live."
    ],
    "layer": 2,
    "non_goals": [
      "Do not bring back a weather tab; important weather appears as attributed news only.",
      "Do not let internal work digests crowd News."
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "nexus-office #1525 (this record)",
      "Acceptance already checked: weather tab absent from phone and native shell; developing headlines survive incomplete perspective coverage; same-input same-model prompt comparison retained raw outputs and the selected output was reviewed.",
      "Runner hold comment Dec 7, 2026: waits on the live Office chat Codex session mid-edit on the same files."
    ],
    "route": "Studio lane; live phone verification at the end.",
    "simplify": "Delete the weather navigation and refresh; the removal is already done, this job deletes nothing further.",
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
        "source": "Current Office chat request relayed verbatim under “Aria asks” on 2026-12-07; original native message ID not provided. Current conversation is the available first-party relay.",
        "text": "the weather does not need to be a separate tab. just remove it entirely it doesn’t matter. if there are important weather events that should surface naturally in the digest. verify it covers breaking news and headlines aggressively so i am up to date on whats going on in the world. also check the news display overall again its still weird the summaries are too short. review the output and see how we can tweak/improve it. probably need to prompt the model better. can we actually run some tests on different prompts w the same info + model to see which prompts work best?"
      }
    ]
  },
  "title": "Finish the news work: verify live on the phone that News shows substantial event explanations and opens attributed reporting, with the focused checks passing; the weather tab removal, headline survival, and prompt comparison are already done. — done when Live phone News shows substantial event explanations and opens attributed reporting, and the focused checks pass."
}
```
<!-- /vaults.issue/v1 -->

</details>

