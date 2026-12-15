# All open work card detail

- Owner: Nexus Office chat. Supersedes #1382 tab approach; #1378 unchanged.
- Summary → `all_open` → `AllOpenWorkScreen`; four tabs on iOS/Mac. Removed Issues tab, stack, enum case, screenshot/deep-link case.
- Live `model.data` inventory; default Owner All, Repo All, Any age, Age sort. Unknown owners join Aria. Filter before grouping; repo order follows first occurrence in sorted items, matching NeedsScreen. Counts reflect filtered rows; header retains inventory total/caption/as-of/errors.
- Existing collapsible repo rows and `OfficeRoute.item` navigation retained. NeedsScreen unchanged.
- Screenshot harness now frames `all-open`; iOS UI regression enters through Summary card and checks controls, collapse/expand, issue navigation.

Validation:

- Swift frontend parse of changed Swift files: passed. `git diff --check`: passed.
- `npm test`: 212 tests; 3 failures, 27 errors in runner suite (sandbox permissions, runner fixtures/process checks). No runner changes.
- Open-work Python suite: 15 tests; 13 passed, 2 errors from existing `collect` mocks returning two values where refresh expects three. No server changes.
- `npm run shot -- --offscreen`: blocked during project generation: “Couldn't find current username.” No PNGs produced; native build, visual/UI checks and live DB/GitHub count comparison remain unverified.
