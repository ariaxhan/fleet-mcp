## Description
`src/data/syncService.ts` contains ~80 lines of field-level merge logic for local vs remote progress. Zero tests. This is the conflict resolution strategy for offline-first data. Bugs here silently lose user progress.

## Fix
Write comprehensive tests for mergeProgress covering: local-only changes, remote-only changes, conflicting changes, empty states, version mismatches.

## Contract
{"goal":"Test syncService merge logic","tier":1,"files":["__tests__/data/syncService.test.ts"],"exit_criteria":"mergeProgress tested with 10+ scenarios including conflict resolution."}