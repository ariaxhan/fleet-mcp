Owner: Office chat

## Goal
Use Aria’s GitHub commits for the streak, including private repositories. Office currently reports 12 from task timestamps; verified commit history shows 227 days through November 26.

## Approach
Replace the streak/calendar input in client/office_summary.py with cached GitHub commit-day evidence. Preserve last-good data on API failure.

## Acceptance
- [ ] Live /v1/summary reports 227 days for November 26, 2026, from GitHub commit evidence.
- [ ] Private commits fill public-history gaps; task updates cannot extend the streak.
- [ ] Regression checks cover gaps, source failures and calendar boundaries.
