Owner: Aria Han

## Goal
iOS 1.3 build 10, carrying the #60 storage recovery fix, is live on the public App Store listing.

### Deadline
2026-12-10T10:00:00-08:00

## Dependencies
Apple App Review approval of iOS 1.3 build 10
Aria's go before any resubmission (epic #43 hard gate)

## Acceptance
- [ ] The public App Store listing shows version 1.3.
- [ ] If Apple rejects 1.3, the review citation is fixed and a new build is submitted after Aria's recorded go.

## Layer 1 - Source record (verbatim)

Source: ariaxhan/paper-rooms#64, issue body, created 2026-11-17T03:39:25Z

> Origin: 1.3 build 8 is live on the App Store; builds 9 and 10 (PR #61, PR #63 at a1da4f6, `MARKETING_VERSION 1.3`, `CURRENT_PROJECT_VERSION 10`) carry the #60 storage recovery fix and the UIScene lifecycle migration but have only gone to TestFlight. Release road: `scripts/release-ios.sh`, `fastlane/Fastfile` lanes `beta`/`metadata`, local skill `paper-rooms-release`. Store submission needs Aria's explicit authority (prior epic #43 hard gate).
> 
> ## Acceptance
> - [ ] Build 10 (or a newer build from main) passes the release-readiness native gate and is processed in App Store Connect
> - [ ] Release notes for the #60 fix written in `fastlane/metadata` and pushed via `fastlane ios metadata`
> - [ ] Aria's go recorded on this issue, then the build submitted for App Store review
> - [ ] App Store listing shows the new version live
> 
> SURFACE OF RECORD: the Paper Rooms App Store listing (URL from the landing page App Store button).

Text SHA256: `300bc5e72c9a835e95d6f19236f0434102de76450fd7c0666c1711de7567f8c2`

Source: ariaxhan/paper-rooms#64, owner comment, 2026-11-17 (exact timestamp not on file)

> Aria's go (2026-11-17): submit the build for App Store review. She is signed in to App Store Connect in Chrome.

Text SHA256: `6aa0fbf570308ff6a0f3f7824afb4e66c24365b43ed0c4f1edde51a8a956d448`

## Layer 2 - Engineered instruction

### Do what
Confirm the public App Store listing shows version 1.3 once Apple approves the already submitted build 10. If Apple rejects 1.3, fix only what the review cites and resubmit after Aria records her go on this issue.

### Done when
The public App Store listing shows version 1.3.

### Non-goals
- No new features in the resubmission
- No metadata changes (that is #72)
- No new build unless Apple rejects 1.3

### Key files
- scripts/release-ios.sh; fastlane/Fastfile lanes beta and metadata; release notes in fastlane/metadata; local skill paper-rooms-release

### Constraints
- Store submission needs Aria's explicit authority (prior epic #43 hard gate)
- Do not submit or resubmit without her recorded go
- The submission releases automatically on approval (automatic_release true)
- Aria only if a resubmission is needed.

### Prior work
- Commit 376c48d submitted 1.3 build 10 for App Review (App Store Connect state WAITING_FOR_REVIEW)
- Build 10 carries the #60 storage recovery fix and the UIScene lifecycle migration (PR #61, PR #63 at a1da4f6)
- Related issues #72 and #73 also wait on this approval

### Route
Lane checks the live listing. If rejected, the lane fixes the cited issue and resubmits only after Aria's go.

### Simplify
Exempt. This is a verification job; there is nothing to delete.

### Concrete example
Build 10 was submitted with `fastlane ios submit version:1.3 build:10`. App Store Connect shows WAITING_FOR_REVIEW, build 10, while the public listing still shows 1.2.

### Known failure modes
- The live listing lags approval; promo text saved on live 1.2 had not shown on the public page hours later
- Screenshots cannot change while a version is in review (see #73, where the 1.3 review was canceled once to allow the screenshot upload)

### Who can do it
network

### Deadline
2026-12-10T10:00:00-08:00

## Interpretation
The original body is preserved verbatim as the first request. Aria's own words for the original ask are not on file; her recorded go is the second request, quoted exactly as written in the thread. The engineered instruction keeps one job (verify 1.3 live) and moves the resubmission path into a conditional branch of the same job. Deadline is estimated from the review wait, not a real due date; the buffer rule sets it a bit early. #64 gates #72 and #73, so all three share the Dec 10 deadline.

### Artifacts
- scripts/release-ios.sh
- fastlane/Fastfile (beta/metadata lanes)
- Commit 376c48d (1.3 build 10 submitted)

### Evidence
- App Store Connect state: WAITING_FOR_REVIEW, build 10, releaseType AFTER_APPROVAL
- Live listing https://apps.apple.com/us/app/paper-rooms/id6780741814 still shows v1.2 (growth-plan check 2026-11-16)
- Build 10 carries the #60 storage recovery fix and the UIScene lifecycle migration (PR #61, PR #63 at a1da4f6)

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
      "text": "The public App Store listing shows version 1.3."
    },
    {
      "done": false,
      "text": "If Apple rejects 1.3, the review citation is fixed and a new build is submitted after Aria's recorded go."
    }
  ],
  "artifacts": [
    "scripts/release-ios.sh",
    "fastlane/Fastfile (beta/metadata lanes)",
    "Commit 376c48d (1.3 build 10 submitted)"
  ],
  "deadline": "2026-12-10T10:00:00-08:00",
  "dependencies": [
    "Apple App Review approval of iOS 1.3 build 10",
    "Aria's go before any resubmission (epic #43 hard gate)"
  ],
  "evidence": [
    "App Store Connect state: WAITING_FOR_REVIEW, build 10, releaseType AFTER_APPROVAL",
    "Live listing https://apps.apple.com/us/app/paper-rooms/id6780741814 still shows v1.2 (growth-plan check 2026-11-16)",
    "Build 10 carries the #60 storage recovery fix and the UIScene lifecycle migration (PR #61, PR #63 at a1da4f6)"
  ],
  "goal": "iOS 1.3 build 10, carrying the #60 storage recovery fix, is live on the public App Store listing.",
  "instruction": {
    "constraints": [
      "Store submission needs Aria's explicit authority (prior epic #43 hard gate)",
      "Do not submit or resubmit without her recorded go",
      "The submission releases automatically on approval (automatic_release true)",
      "Aria only if a resubmission is needed."
    ],
    "deadline": "2026-12-10T10:00:00-08:00",
    "do_what": "Confirm the public App Store listing shows version 1.3 once Apple approves the already submitted build 10. If Apple rejects 1.3, fix only what the review cites and resubmit after Aria records her go on this issue.",
    "done_when": "The public App Store listing shows version 1.3.",
    "example": "Build 10 was submitted with `fastlane ios submit version:1.3 build:10`. App Store Connect shows WAITING_FOR_REVIEW, build 10, while the public listing still shows 1.2.",
    "key_files": [
      "scripts/release-ios.sh; fastlane/Fastfile lanes beta and metadata; release notes in fastlane/metadata; local skill paper-rooms-release"
    ],
    "known_failure_modes": [
      "The live listing lags approval; promo text saved on live 1.2 had not shown on the public page hours later",
      "Screenshots cannot change while a version is in review (see #73, where the 1.3 review was canceled once to allow the screenshot upload)"
    ],
    "layer": 2,
    "non_goals": [
      "No new features in the resubmission",
      "No metadata changes (that is #72)",
      "No new build unless Apple rejects 1.3"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "Commit 376c48d submitted 1.3 build 10 for App Review (App Store Connect state WAITING_FOR_REVIEW)",
      "Build 10 carries the #60 storage recovery fix and the UIScene lifecycle migration (PR #61, PR #63 at a1da4f6)",
      "Related issues #72 and #73 also wait on this approval"
    ],
    "route": "Lane checks the live listing. If rejected, the lane fixes the cited issue and resubmits only after Aria's go.",
    "simplify": "Exempt. This is a verification job; there is nothing to delete.",
    "who_can_do_it": "network"
  },
  "interpretation": "The original body is preserved verbatim as the first request. Aria's own words for the original ask are not on file; her recorded go is the second request, quoted exactly as written in the thread. The engineered instruction keeps one job (verify 1.3 live) and moves the resubmission path into a conditional branch of the same job. Deadline is estimated from the review wait, not a real due date; the buffer rule sets it a bit early. #64 gates #72 and #73, so all three share the Dec 10 deadline.",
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
        "source": "ariaxhan/paper-rooms#64, issue body, created 2026-11-17T03:39:25Z",
        "text": "Origin: 1.3 build 8 is live on the App Store; builds 9 and 10 (PR #61, PR #63 at a1da4f6, `MARKETING_VERSION 1.3`, `CURRENT_PROJECT_VERSION 10`) carry the #60 storage recovery fix and the UIScene lifecycle migration but have only gone to TestFlight. Release road: `scripts/release-ios.sh`, `fastlane/Fastfile` lanes `beta`/`metadata`, local skill `paper-rooms-release`. Store submission needs Aria's explicit authority (prior epic #43 hard gate).\n\n## Acceptance\n- [ ] Build 10 (or a newer build from main) passes the release-readiness native gate and is processed in App Store Connect\n- [ ] Release notes for the #60 fix written in `fastlane/metadata` and pushed via `fastlane ios metadata`\n- [ ] Aria's go recorded on this issue, then the build submitted for App Store review\n- [ ] App Store listing shows the new version live\n\nSURFACE OF RECORD: the Paper Rooms App Store listing (URL from the landing page App Store button)."
      },
      {
        "source": "ariaxhan/paper-rooms#64, owner comment, 2026-11-17 (exact timestamp not on file)",
        "text": "Aria's go (2026-11-17): submit the build for App Store review. She is signed in to App Store Connect in Chrome."
      }
    ]
  },
  "title": "Confirm Paper Rooms 1.3 build 10 (storage fix) is live on the App Store. Done when the public App Store listing shows version 1.3."
}
```
<!-- /vaults.issue/v1 -->

</details>
