## Context

Aria: the app shows 200 jobs. Why? She wants all of them relevant and fully functional. There is a long history of failing jobs; she is over it. Make sure they do not fail.

## Scope

Enumerate all 200 jobs from the app's job store and classify each (live/stale/duplicate/failing/unknown). Answer "why 200" in this issue: what created the count. Remove or fix: stale/duplicate jobs removed (or archived with a record); failing jobs fixed at the root cause. Prove the set is healthy over a verification window.

## Acceptance

- [ ] All 200 jobs enumerated from the job store and classified (live/stale/duplicate/failing/unknown), with the classification recorded in this issue
- [ ] The "why 200" question is answered in this issue (what created the count)
- [ ] Stale/duplicate jobs are removed or archived, with a record of what was removed and why
- [ ] Every failing job is fixed at its root cause (not restarted and hoped); no job in the final set fails during a 24h verification window
- [ ] Findings about Muse-side jobs are sent to Muse via the file inbox, not edited directly by the runner
- [ ] Verified live against the real job store

