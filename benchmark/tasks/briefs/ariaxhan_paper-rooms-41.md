Owner: Aria Han

## Goal
The Quanta article opens with its full body in the reading room, proving free-to-read article bodies are kept on device.

### Deadline
2026-12-14T10:00:00-08:00

## Acceptance
- [ ] The WebKit fixture test passes locally (reason recorded if not in CI).
- [ ] The Quanta URL opens with the full article body in the reading room in the iOS Simulator (screenshot attached).

## Layer 1 - Source record (verbatim)

Source: ariaxhan/paper-rooms#41, issue body, created 2026-08-08T19:06:19Z

> Origin: Aria's device pass (epic #27): the Quanta article https://www.quantamagazine.org/how-do-machines-grok-data-20240412/ shows metadata + READ AT THE SOURCE though it is freely readable. Body extraction in `src/ingest/web.ts` bails. Needs Aria's product call: keep the body of free-to-read, non-CC articles on device, or stay metadata-only.
> 
> ## Acceptance
> - [ ] Aria's decision recorded on this issue (cache body for free-to-read non-CC, or metadata only)
> - [ ] If caching: the Quanta URL opens with the full article body in the reading room (WebKit test with a fixture)
> - [ ] If metadata only: the source card says why the body is not kept, instead of implying extraction failed
> 
> SURFACE OF RECORD: Paper Rooms reading room for the Quanta URL (TestFlight build).

Text SHA256: `67065c74c463c4cd73acaf48ffe1e8c2e913467a254662aa005572f0871f7327`

Source: ariaxhan/paper-rooms#41, owner-decision comment, 2026-11-17 (exact timestamp not on file)

> Owner decision (Aria 2026-11-17): yes, cache free-to-read article bodies on device. Implement it.

Text SHA256: `99d055b9661d804f261034898fc6af80c78707d0ba6e3dfbabac970103819b34`

## Layer 2 - Engineered instruction

### Do what
Verify the landed body-caching implementation with the WebKit fixture test and with a device check of the Quanta URL on a TestFlight build.

### Done when
The Quanta URL opens with the full article body in the reading room, proven by the passing WebKit fixture test and an iOS Simulator screenshot.

### Non-goals
- No change to the license allowlist beyond what Aria decided
- Do not widen caching further
- Do not touch the Creative Commons, .gov, .mil, wiki, or Standard Ebooks branches

### Key files
- src/ingest/web.ts (detectCachePermission, lines 501-515; extractReadableSections, lines 520-556); the WebKit fixture test added with the implementation (tests/e2e/quanta-body.mjs); commit 1908bb9

### Constraints
- Data-retention boundary
- Caching free-to-read bodies inverts the file premise from copy only what is granted to copy unless refused for free-to-read sites
- The header comment at the top of src/ingest/web.ts must say the new stance out loud if it does not already
- No silent fallback
- TestFlight not required: the point is app behavior, which the iOS Simulator proves; install-from-TestFlight is not what this issue tests.
- Aria Dec 12 2026 (coordinator brief, verbatim): "Anything a lane or simulator can prove gets done by a lane."

### Prior work
- Commit 1908bb9 landed the implementation (keep free-to-read article bodies on device)
- The decision record in the thread offered three options and Aria picked caching
- Issue #67 carries the App Group repair this issue's TestFlight check also needs

### Route
Lane: run the WebKit fixture test locally (record why not CI), build and open the Quanta URL in the iOS Simulator via xcrun simctl; screenshot is the proof.

### Simplify
Exempt as a deletion, but the decision itself simplified the policy to one rule: cache free-to-read bodies on device. Nothing further to delete.

### Concrete example
The Quanta article https://www.quantamagazine.org/how-do-machines-grok-data-20240412/ fetched fine live (HTTP 200, 220,929 bytes, real title, no challenge markers) but stayed link-only because Quanta carries no Creative Commons or public-domain signal.

### Known failure modes
- Every GitHub Actions run since 2026-11-04 ends in startup_failure with no jobs started, so the WebKit test cannot run in CI
- TestFlight signing needs the App Group repair (same blocker as #67)

### Who can do it
agent

### Deadline
2026-12-14T10:00:00-08:00

## Interpretation
The original body is preserved verbatim as the first request. Aria's own words for the original ask are not on file; her decision to cache is the second request, quoted exactly, and it resolves the metadata-only branch of the original acceptance, which is why the engineered instruction drops that branch. The mechanism findings in the thread (allowlist, no extraction threshold) are evidence, not requests, and are cited in Evidence. Deadline is estimated. This is the oldest open issue (opened 2026-08-08).

### Artifacts
- src/ingest/web.ts
- tests/e2e/quanta-body.mjs
- Commit 1908bb9 (keep free-to-read article bodies on device)

### Evidence
- Implementation landed (commit 1908bb9); npm test and npm run build pass locally
- Quanta fetches live: HTTP 200, text/html, 220,929 bytes, real title, no challenge markers, no encoding mismatch
- detectCachePermission (src/ingest/web.ts:501-515) is a license allowlist; extractReadableSections (:520-556) has no length or density bail-out
- Every GitHub Actions run since 2026-11-04 ends in startup_failure, no jobs started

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
      "text": "The WebKit fixture test passes locally (reason recorded if not in CI)."
    },
    {
      "done": false,
      "text": "The Quanta URL opens with the full article body in the reading room in the iOS Simulator (screenshot attached)."
    }
  ],
  "artifacts": [
    "src/ingest/web.ts",
    "tests/e2e/quanta-body.mjs",
    "Commit 1908bb9 (keep free-to-read article bodies on device)"
  ],
  "deadline": "2026-12-14T10:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Implementation landed (commit 1908bb9); npm test and npm run build pass locally",
    "Quanta fetches live: HTTP 200, text/html, 220,929 bytes, real title, no challenge markers, no encoding mismatch",
    "detectCachePermission (src/ingest/web.ts:501-515) is a license allowlist; extractReadableSections (:520-556) has no length or density bail-out",
    "Every GitHub Actions run since 2026-11-04 ends in startup_failure, no jobs started"
  ],
  "goal": "The Quanta article opens with its full body in the reading room, proving free-to-read article bodies are kept on device.",
  "instruction": {
    "constraints": [
      "Data-retention boundary",
      "Caching free-to-read bodies inverts the file premise from copy only what is granted to copy unless refused for free-to-read sites",
      "The header comment at the top of src/ingest/web.ts must say the new stance out loud if it does not already",
      "No silent fallback",
      "TestFlight not required: the point is app behavior, which the iOS Simulator proves; install-from-TestFlight is not what this issue tests.",
      "Aria Dec 12 2026 (coordinator brief, verbatim): \"Anything a lane or simulator can prove gets done by a lane.\""
    ],
    "deadline": "2026-12-14T10:00:00-08:00",
    "do_what": "Verify the landed body-caching implementation with the WebKit fixture test and with a device check of the Quanta URL on a TestFlight build.",
    "done_when": "The Quanta URL opens with the full article body in the reading room, proven by the passing WebKit fixture test and an iOS Simulator screenshot.",
    "example": "The Quanta article https://www.quantamagazine.org/how-do-machines-grok-data-20240412/ fetched fine live (HTTP 200, 220,929 bytes, real title, no challenge markers) but stayed link-only because Quanta carries no Creative Commons or public-domain signal.",
    "key_files": [
      "src/ingest/web.ts (detectCachePermission, lines 501-515; extractReadableSections, lines 520-556); the WebKit fixture test added with the implementation (tests/e2e/quanta-body.mjs); commit 1908bb9"
    ],
    "known_failure_modes": [
      "Every GitHub Actions run since 2026-11-04 ends in startup_failure with no jobs started, so the WebKit test cannot run in CI",
      "TestFlight signing needs the App Group repair (same blocker as #67)"
    ],
    "layer": 2,
    "non_goals": [
      "No change to the license allowlist beyond what Aria decided",
      "Do not widen caching further",
      "Do not touch the Creative Commons, .gov, .mil, wiki, or Standard Ebooks branches"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "Commit 1908bb9 landed the implementation (keep free-to-read article bodies on device)",
      "The decision record in the thread offered three options and Aria picked caching",
      "Issue #67 carries the App Group repair this issue's TestFlight check also needs"
    ],
    "route": "Lane: run the WebKit fixture test locally (record why not CI), build and open the Quanta URL in the iOS Simulator via xcrun simctl; screenshot is the proof.",
    "simplify": "Exempt as a deletion, but the decision itself simplified the policy to one rule: cache free-to-read bodies on device. Nothing further to delete.",
    "who_can_do_it": "agent"
  },
  "interpretation": "The original body is preserved verbatim as the first request. Aria's own words for the original ask are not on file; her decision to cache is the second request, quoted exactly, and it resolves the metadata-only branch of the original acceptance, which is why the engineered instruction drops that branch. The mechanism findings in the thread (allowlist, no extraction threshold) are evidence, not requests, and are cited in Evidence. Deadline is estimated. This is the oldest open issue (opened 2026-08-08).",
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
        "source": "ariaxhan/paper-rooms#41, issue body, created 2026-08-08T19:06:19Z",
        "text": "Origin: Aria's device pass (epic #27): the Quanta article https://www.quantamagazine.org/how-do-machines-grok-data-20240412/ shows metadata + READ AT THE SOURCE though it is freely readable. Body extraction in `src/ingest/web.ts` bails. Needs Aria's product call: keep the body of free-to-read, non-CC articles on device, or stay metadata-only.\n\n## Acceptance\n- [ ] Aria's decision recorded on this issue (cache body for free-to-read non-CC, or metadata only)\n- [ ] If caching: the Quanta URL opens with the full article body in the reading room (WebKit test with a fixture)\n- [ ] If metadata only: the source card says why the body is not kept, instead of implying extraction failed\n\nSURFACE OF RECORD: Paper Rooms reading room for the Quanta URL (TestFlight build)."
      },
      {
        "source": "ariaxhan/paper-rooms#41, owner-decision comment, 2026-11-17 (exact timestamp not on file)",
        "text": "Owner decision (Aria 2026-11-17): yes, cache free-to-read article bodies on device. Implement it."
      }
    ]
  },
  "title": "Verify full-body caching of free-to-read web articles. Done when the Quanta URL opens with the full body in the reading room, proven by the WebKit fixture test and a TestFlight device check."
}
```
<!-- /vaults.issue/v1 -->

</details>

