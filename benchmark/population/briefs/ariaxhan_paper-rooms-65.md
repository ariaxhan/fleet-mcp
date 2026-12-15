Owner: Aria Han

## Goal
A signed Android 1.3 release build installs on an emulator, launches, and keeps a shelved paper across relaunch.

### Deadline
2026-12-12T10:00:00-08:00

## Acceptance
- [ ] Android version is set from the same source as iOS (versionName 1.3, versionCode incremented), with no split version source.
- [ ] bash scripts/release-android.sh produces a signed app-release.aab on the Studio.
- [ ] The release build installs and launches on an Android emulator; a paper brought to the desk persists across relaunch.
- [ ] fastlane android metadata inputs exist under fastlane/metadata/android/en-US (title, short and full description, screenshots).

## Layer 1 - Source record (verbatim)

Source: ariaxhan/paper-rooms#65, issue body, created 2026-11-17T03:39:26Z

> Origin: Android is "fully deferred" (`_meta/DEFERRED-app-store.md`). `android/app/build.gradle` is still `versionCode 1` / `versionName "1.0"` while iOS is 1.3, and no signed AAB has been proven since the Android lanes were written. `scripts/release-android.sh` builds the AAB with the keychain-sourced upload keystore (`_meta/keys/paper-rooms-upload.jks`).
> 
> ## Acceptance
> - [ ] Android version set from the same source as iOS (versionName 1.3, versionCode incremented), no split version source
> - [ ] `bash scripts/release-android.sh` produces a signed `app-release.aab` on the Studio
> - [ ] The release build installs and launches on an Android emulator; a paper brought to the desk persists across relaunch
> - [ ] `fastlane android metadata` inputs exist under `fastlane/metadata/android/en-US` (title, short and full description, screenshots)
> 
> SURFACE OF RECORD: emulator screenshot of the desk with a shelved paper, attached to this issue.

Text SHA256: `046d25415b23a4dc503481861c868f54f5d44718b92cdbc546a692feef07c302`

## Layer 2 - Engineered instruction

### Do what
Set the Android version from the same source as iOS, run scripts/release-android.sh on the Studio to produce a signed AAB, and verify the release build on an Android emulator.

### Done when
A signed app-release.aab exists; it installs and launches on an Android emulator; and a paper brought to the desk persists across relaunch.

### Non-goals
- No store submission
- No Play listing (that is #66)
- No new Android features

### Key files
- scripts/release-android.sh; android/app/build.gradle (currently versionCode 1, versionName 1.0); _meta/DEFERRED-app-store.md; keychain-sourced upload keystore _meta/keys/paper-rooms-upload.jks

### Constraints
- Android is fully deferred per _meta/DEFERRED-app-store.md; this issue is the authorized exception for proving one signed build
- Lane runs bash scripts/release-android.sh on the Studio and verifies on an Android emulator; no store upload (that is #66).
- Aria Dec 12 2026 (coordinator brief, verbatim): "Anything a lane or simulator can prove gets done by a lane."

### Prior work
- iOS is at 1.3 while Android is still at versionCode 1 and versionName 1.0
- No signed AAB has been proven since the Android lanes were written
- The iOS equivalent, 1.3 build 10, went through fastlane ios submit (commit 376c48d, issue #64)

### Route
Lane: set version, run scripts/release-android.sh on the Studio (keystore on disk), install on an Android emulator, screenshot a shelved paper after relaunch. Aria Dec 12: anything a lane or simulator can prove gets done by a lane.

### Simplify
Delete the split version source. Android takes its version from the same source as iOS; no second version source remains.

### Concrete example
iOS 1.3 build 10 was proven through the App Store submission path. Android has never had an equivalent proven signed build.

### Known failure modes

### Who can do it
agent

### Deadline
2026-12-12T10:00:00-08:00

## Interpretation
The original body is preserved verbatim as the only request; Aria's own words for the original ask are not on file. The engineered instruction keeps the version-unification work and the signed-build proof as one job, with Aria's authorization as the explicit dependency. The emulator screenshot named as the surface of record becomes an artifact of the verification. Deadline is estimated; Dec 12 sits ahead of #66 (Dec 14), which needs this build.

### Artifacts
- scripts/release-android.sh
- android/app/build.gradle
- _meta/DEFERRED-app-store.md

### Evidence
- android/app/build.gradle is versionCode 1 / versionName 1.0 while iOS is 1.3
- scripts/release-android.sh builds the AAB with the keychain-sourced upload keystore (_meta/keys/paper-rooms-upload.jks)
- No signed AAB has been proven since the Android lanes were written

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
      "text": "Android version is set from the same source as iOS (versionName 1.3, versionCode incremented), with no split version source."
    },
    {
      "done": false,
      "text": "bash scripts/release-android.sh produces a signed app-release.aab on the Studio."
    },
    {
      "done": false,
      "text": "The release build installs and launches on an Android emulator; a paper brought to the desk persists across relaunch."
    },
    {
      "done": false,
      "text": "fastlane android metadata inputs exist under fastlane/metadata/android/en-US (title, short and full description, screenshots)."
    }
  ],
  "artifacts": [
    "scripts/release-android.sh",
    "android/app/build.gradle",
    "_meta/DEFERRED-app-store.md"
  ],
  "deadline": "2026-12-12T10:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "android/app/build.gradle is versionCode 1 / versionName 1.0 while iOS is 1.3",
    "scripts/release-android.sh builds the AAB with the keychain-sourced upload keystore (_meta/keys/paper-rooms-upload.jks)",
    "No signed AAB has been proven since the Android lanes were written"
  ],
  "goal": "A signed Android 1.3 release build installs on an emulator, launches, and keeps a shelved paper across relaunch.",
  "instruction": {
    "constraints": [
      "Android is fully deferred per _meta/DEFERRED-app-store.md; this issue is the authorized exception for proving one signed build",
      "Lane runs bash scripts/release-android.sh on the Studio and verifies on an Android emulator; no store upload (that is #66).",
      "Aria Dec 12 2026 (coordinator brief, verbatim): \"Anything a lane or simulator can prove gets done by a lane.\""
    ],
    "deadline": "2026-12-12T10:00:00-08:00",
    "do_what": "Set the Android version from the same source as iOS, run scripts/release-android.sh on the Studio to produce a signed AAB, and verify the release build on an Android emulator.",
    "done_when": "A signed app-release.aab exists; it installs and launches on an Android emulator; and a paper brought to the desk persists across relaunch.",
    "example": "iOS 1.3 build 10 was proven through the App Store submission path. Android has never had an equivalent proven signed build.",
    "key_files": [
      "scripts/release-android.sh; android/app/build.gradle (currently versionCode 1, versionName 1.0); _meta/DEFERRED-app-store.md; keychain-sourced upload keystore _meta/keys/paper-rooms-upload.jks"
    ],
    "known_failure_modes": [],
    "layer": 2,
    "non_goals": [
      "No store submission",
      "No Play listing (that is #66)",
      "No new Android features"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "iOS is at 1.3 while Android is still at versionCode 1 and versionName 1.0",
      "No signed AAB has been proven since the Android lanes were written",
      "The iOS equivalent, 1.3 build 10, went through fastlane ios submit (commit 376c48d, issue #64)"
    ],
    "route": "Lane: set version, run scripts/release-android.sh on the Studio (keystore on disk), install on an Android emulator, screenshot a shelved paper after relaunch. Aria Dec 12: anything a lane or simulator can prove gets done by a lane.",
    "simplify": "Delete the split version source. Android takes its version from the same source as iOS; no second version source remains.",
    "who_can_do_it": "agent"
  },
  "interpretation": "The original body is preserved verbatim as the only request; Aria's own words for the original ask are not on file. The engineered instruction keeps the version-unification work and the signed-build proof as one job, with Aria's authorization as the explicit dependency. The emulator screenshot named as the surface of record becomes an artifact of the verification. Deadline is estimated; Dec 12 sits ahead of #66 (Dec 14), which needs this build.",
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
        "source": "ariaxhan/paper-rooms#65, issue body, created 2026-11-17T03:39:26Z",
        "text": "Origin: Android is \"fully deferred\" (`_meta/DEFERRED-app-store.md`). `android/app/build.gradle` is still `versionCode 1` / `versionName \"1.0\"` while iOS is 1.3, and no signed AAB has been proven since the Android lanes were written. `scripts/release-android.sh` builds the AAB with the keychain-sourced upload keystore (`_meta/keys/paper-rooms-upload.jks`).\n\n## Acceptance\n- [ ] Android version set from the same source as iOS (versionName 1.3, versionCode incremented), no split version source\n- [ ] `bash scripts/release-android.sh` produces a signed `app-release.aab` on the Studio\n- [ ] The release build installs and launches on an Android emulator; a paper brought to the desk persists across relaunch\n- [ ] `fastlane android metadata` inputs exist under `fastlane/metadata/android/en-US` (title, short and full description, screenshots)\n\nSURFACE OF RECORD: emulator screenshot of the desk with a shelved paper, attached to this issue."
      }
    ]
  },
  "title": "Build and verify the signed Android 1.3 release. Done when a signed app-release.aab installs and launches on an emulator and a paper brought to the desk persists across relaunch."
}
```
<!-- /vaults.issue/v1 -->

</details>

