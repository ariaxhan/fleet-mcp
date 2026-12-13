Origin: Studio nightly tidy, 2026-11-12 21:12 PT: the close act returned NOTFOUND for all 7 CLOSE tabs because AppleScript addressed a transient headless Playwright Chrome instead of Aria's default-profile Chrome. The job is Muse's `studio-nightly-tidy` (daily 21:12 PT), defined in `workspace/goals/ai-systems-that-work-unattended/crons/daily/studio-nightly-tidy__daily@21:12:00.md` (Section A). Fix direction: re-verify the Chrome instance set immediately before the close act, not only at census.

## Acceptance
- [ ] The tidy close act re-checks the Chrome instance set at close time and targets only the default-profile instance (or skips with a logged reason)
- [ ] A test run with a headless Chrome live during the close act closes the intended tabs, with no NOTFOUND for default-profile tabs
- [ ] The next scheduled nightly tidy receipt shows `channel_ok` true

SURFACE OF RECORD: the studio-nightly-tidy run receipt (no visible web surface).

