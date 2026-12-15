17 tests failing across 6 suites after FSRS integration. progressReducer tests expect old linear decay values. unlock.test.ts expects old locked behavior. Tests need updating to match new FSRS and unit-test-skip logic.

**Files:** __tests__/state/progress/progressReducer.test.ts, __tests__/domain/content/unlock.test.ts
**Priority:** P1 - CI is now blocking