## Description
`app/(tabs)/stats.tsx:645` - Mastery milestone shows `current={65} total={100}` hardcoded, not derived from actual concept strength data.

## Fix
Calculate mastery percentage from actual concept strengths in progress state.

## Contract
{"goal":"Derive milestone data from real progress","tier":1,"files":["app/(tabs)/stats.tsx"],"exit_criteria":"Milestones reflect actual user progress data."}