Owner: Aria Han

## Goal
A first-screenshot messaging Product Page Optimization test is running on the App Store listing, with the subtitle fixed.

### Deadline
2026-12-14T10:00:00-08:00

## Dependencies
Aria creates the PPO test in App Store Connect, or explicitly authorizes an agent to create it through the App Store Connect API

## Acceptance
- [ ] The first-screenshot Product Page Optimization test is running in App Store Connect.
- [ ] Once the test is significant, the conversion result is recorded in docs/growth-plan.md and the winning first-screenshot caption is applied.

## Layer 1 - Source record (verbatim)

Source: ariaxhan/paper-rooms#74, issue body, created 2026-11-17T03:48:27Z

> A Product Page Optimization test runs on the App Store listing comparing two subtitles. **Changes the live store listing (test treatment).**
> 
> **Why:** docs/growth-plan.md, "App Store optimization" (subtitle alternative). Evidence: live listing https://apps.apple.com/us/app/paper-rooms/id6780741814; the plan's north-star metric is product page conversion rate.
> 
> ## Acceptance
> - [ ] PPO test running: "arXiv, DOI &amp; PubMed papers" vs "Read papers. No account, no AI"
> - [ ] Result (conversion per treatment) recorded in docs/growth-plan.md once significant
> - [ ] Winning subtitle applied to `fastlane/metadata/en-US/subtitle.txt`
> 
> SURFACE OF RECORD: https://apps.apple.com/us/app/paper-rooms/id6780741814 (App Store Connect Product Page Optimization)

Text SHA256: `5a13cf8184b85ca774f1f91a12c06812a40c6af10db2a98fb62ce1bd253381ce`

Source: ariaxhan/paper-rooms#74, owner-decision comment (date not on file)

> Owner decision: Replace subtitle PPO with a first-screenshot messaging PPO test, keeping the subtitle fixed.

Text SHA256: `a2c63fb09fde3b313cc47cddfef40ca0b8d4273235c79fd480b73be54f7029d8`

## Layer 2 - Engineered instruction

### Do what
Start the first-screenshot messaging Product Page Optimization test in App Store Connect using the treatments on main. Then, once the test reaches significance, record the conversion result in docs/growth-plan.md and apply the winning first-screenshot caption.

### Done when
The first-screenshot Product Page Optimization test is running in App Store Connect.

### Non-goals
- No subtitle test
- The subtitle stays fixed
- No second experiment alongside this one

### Key files
- fastlane/ppo/74/treatment-a and fastlane/ppo/74/treatment-b; docs/growth-plan.md, section '#74 PPO test setup'

### Constraints
- Apple Product Page Optimization does not support subtitle treatments; the original subtitle test was infeasible and is dropped
- Test setup: 2 treatments, 33 percent traffic each, all localizations off except en-US
- Held constant: subtitle, icon, screenshots 2 through 6
- Metric: conversion rate
- Wait for Apple's 90 percent confidence badge before calling a winner
- Starting the test changes the live store listing and the repo instructions reserve that for Aria; alternatively Aria explicitly authorizes an agent to create and start the test through the App Store Connect API using the treatment assets on main.

### Prior work
- Commit 48d857c prepared the first-screenshot treatments per the owner decision. docs/growth-plan.md '#74 PPO test setup' (2026-11-17, owner-revised scope) is the setup of record
- Related issue #73 is the captioned screenshot set; the control is the live first screenshot captioned 'The whole paper, not the abstract'

### Route
Lane: create and start the first-screenshot PPO test through the App Store Connect API (appStoreVersionExperiments) with key BW679977YC in _meta/keys; no spending involved.

### Simplify
Delete the subtitle-comparison experiment. Only the first-screenshot test runs.

### Concrete example
Control is the live first screenshot captioned 'The whole paper, not the abstract'. Treatment A is captioned 'arXiv, DOI &amp; PubMed papers'. Treatment B is captioned 'Read papers. No account, no AI'.

### Known failure modes
- The original plan failed on feasibility: Apple Product Page Optimization does not support subtitle treatments
- Starting the test changes the live listing, which is why it is reserved for Aria

### Who can do it
agent

### Deadline
2026-12-14T10:00:00-08:00

## Interpretation
The original body is preserved verbatim as the first request, even though its subtitle-comparison plan is superseded; it is the record of what was first asked. Aria's own words for the original ask are not on file. Her decision replacing the subtitle test with a first-screenshot test is the second request, quoted exactly, and the engineered instruction follows the decision, not the superseded body: the subtitle stays fixed, the two captions become first-screenshot treatments, and the winning caption applies to the first screenshot, not to subtitle.txt. Deadline is estimated; the work waits on Aria's action in App Store Connect.

### Artifacts
- fastlane/ppo/74/treatment-a
- fastlane/ppo/74/treatment-b
- docs/growth-plan.md, section #74 PPO test setup

### Evidence
- docs/growth-plan.md '#74 PPO test setup' (2026-11-17, owner-revised scope): 2 treatments, 33 percent traffic each, en-US only, subtitle/icon/screenshots 2-6 held constant, metric conversion rate, wait for Apple's 90 percent confidence badge
- Treatment assets and test setup are on main; the test itself is not running
- Commit 48d857c: first-screenshot PPO treatments per owner decision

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
      "text": "The first-screenshot Product Page Optimization test is running in App Store Connect."
    },
    {
      "done": false,
      "text": "Once the test is significant, the conversion result is recorded in docs/growth-plan.md and the winning first-screenshot caption is applied."
    }
  ],
  "artifacts": [
    "fastlane/ppo/74/treatment-a",
    "fastlane/ppo/74/treatment-b",
    "docs/growth-plan.md, section #74 PPO test setup"
  ],
  "deadline": "2026-12-14T10:00:00-08:00",
  "dependencies": [
    "Aria creates the PPO test in App Store Connect, or explicitly authorizes an agent to create it through the App Store Connect API"
  ],
  "evidence": [
    "docs/growth-plan.md '#74 PPO test setup' (2026-11-17, owner-revised scope): 2 treatments, 33 percent traffic each, en-US only, subtitle/icon/screenshots 2-6 held constant, metric conversion rate, wait for Apple's 90 percent confidence badge",
    "Treatment assets and test setup are on main; the test itself is not running",
    "Commit 48d857c: first-screenshot PPO treatments per owner decision"
  ],
  "goal": "A first-screenshot messaging Product Page Optimization test is running on the App Store listing, with the subtitle fixed.",
  "instruction": {
    "constraints": [
      "Apple Product Page Optimization does not support subtitle treatments; the original subtitle test was infeasible and is dropped",
      "Test setup: 2 treatments, 33 percent traffic each, all localizations off except en-US",
      "Held constant: subtitle, icon, screenshots 2 through 6",
      "Metric: conversion rate",
      "Wait for Apple's 90 percent confidence badge before calling a winner",
      "Starting the test changes the live store listing and the repo instructions reserve that for Aria; alternatively Aria explicitly authorizes an agent to create and start the test through the App Store Connect API using the treatment assets on main."
    ],
    "deadline": "2026-12-14T10:00:00-08:00",
    "do_what": "Start the first-screenshot messaging Product Page Optimization test in App Store Connect using the treatments on main. Then, once the test reaches significance, record the conversion result in docs/growth-plan.md and apply the winning first-screenshot caption.",
    "done_when": "The first-screenshot Product Page Optimization test is running in App Store Connect.",
    "example": "Control is the live first screenshot captioned 'The whole paper, not the abstract'. Treatment A is captioned 'arXiv, DOI & PubMed papers'. Treatment B is captioned 'Read papers. No account, no AI'.",
    "key_files": [
      "fastlane/ppo/74/treatment-a and fastlane/ppo/74/treatment-b; docs/growth-plan.md, section '#74 PPO test setup'"
    ],
    "known_failure_modes": [
      "The original plan failed on feasibility: Apple Product Page Optimization does not support subtitle treatments",
      "Starting the test changes the live listing, which is why it is reserved for Aria"
    ],
    "layer": 2,
    "non_goals": [
      "No subtitle test",
      "The subtitle stays fixed",
      "No second experiment alongside this one"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "Commit 48d857c prepared the first-screenshot treatments per the owner decision. docs/growth-plan.md '#74 PPO test setup' (2026-11-17, owner-revised scope) is the setup of record",
      "Related issue #73 is the captioned screenshot set; the control is the live first screenshot captioned 'The whole paper, not the abstract'"
    ],
    "route": "Lane: create and start the first-screenshot PPO test through the App Store Connect API (appStoreVersionExperiments) with key BW679977YC in _meta/keys; no spending involved.",
    "simplify": "Delete the subtitle-comparison experiment. Only the first-screenshot test runs.",
    "who_can_do_it": "agent"
  },
  "interpretation": "The original body is preserved verbatim as the first request, even though its subtitle-comparison plan is superseded; it is the record of what was first asked. Aria's own words for the original ask are not on file. Her decision replacing the subtitle test with a first-screenshot test is the second request, quoted exactly, and the engineered instruction follows the decision, not the superseded body: the subtitle stays fixed, the two captions become first-screenshot treatments, and the winning caption applies to the first screenshot, not to subtitle.txt. Deadline is estimated; the work waits on Aria's action in App Store Connect.",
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
        "source": "ariaxhan/paper-rooms#74, issue body, created 2026-11-17T03:48:27Z",
        "text": "A Product Page Optimization test runs on the App Store listing comparing two subtitles. **Changes the live store listing (test treatment).**\n\n**Why:** docs/growth-plan.md, \"App Store optimization\" (subtitle alternative). Evidence: live listing https://apps.apple.com/us/app/paper-rooms/id6780741814; the plan's north-star metric is product page conversion rate.\n\n## Acceptance\n- [ ] PPO test running: \"arXiv, DOI & PubMed papers\" vs \"Read papers. No account, no AI\"\n- [ ] Result (conversion per treatment) recorded in docs/growth-plan.md once significant\n- [ ] Winning subtitle applied to `fastlane/metadata/en-US/subtitle.txt`\n\nSURFACE OF RECORD: https://apps.apple.com/us/app/paper-rooms/id6780741814 (App Store Connect Product Page Optimization)"
      },
      {
        "source": "ariaxhan/paper-rooms#74, owner-decision comment (date not on file)",
        "text": "Owner decision: Replace subtitle PPO with a first-screenshot messaging PPO test, keeping the subtitle fixed."
      }
    ]
  },
  "title": "Start the first-screenshot Product Page Optimization test in App Store Connect. Done when the test is running in App Store Connect."
}
```
<!-- /vaults.issue/v1 -->

</details>

