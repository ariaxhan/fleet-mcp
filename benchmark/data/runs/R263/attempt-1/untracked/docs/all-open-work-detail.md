# All open work detail

Owner: Nexus Office chat. Supersedes #1382's separate Issues tab; #1378 remains separate.

- Summary → blue All open work card → live `all_open` inventory, grouped by repo.
- Four tabs on iOS/Mac; Issues screen, stack, tab case and screenshot deep link removed.
- Owner defaults to All. Aria includes unrecorded owners; Tim requires recorded Tim ownership.
- Repo choices come from the entire pool; age thresholds are inclusive. Age/Priority/Repo comparators match Needs You. Filtering precedes grouping; sorted first occurrence determines section order and counts reflect matching rows.
- Existing count/caption/as-of, incomplete-inventory evidence, recorded row details and item navigation retained.
- Existing summary payload now includes runner owner/priority/creation metadata for every matched task. Untracked issues use GitHub creation time, falling back to update time for older caches.
- NeedsScreen unchanged; no new endpoint, intake or registry changes.

Validation in detached task worktree:

- Inventory regression suite: 17 passed, including metadata and age fallback coverage. Corrected two existing mocks to return the collector's three-value result.
- Swift parser: passed for changed native files. `git diff --check`: passed.
- `npm test`: 212 run; 3 failures, 27 errors (includes sandbox-denied filesystem/process operations and a test importing the installed checkout).
- `npm run shot -- --offscreen`: blocked before build by xcodegen, “Couldn't find current username.” No new screenshots available; native build, visual review and interactive controls remain unverified.
- Screenshot harness now frames Summary → All open work as `all-open`.
- Live runner/GitHub counts not checked: task prohibits live upstream services.
