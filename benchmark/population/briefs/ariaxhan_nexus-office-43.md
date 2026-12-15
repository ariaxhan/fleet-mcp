🔧 ready to build

**In one line:** the roster has one order and no filter, so a person with 12 desks reads all 12 to find the one that moved.

| | |
|---|---|
| Sort | recent · A-Z · open issues · open PRs · needs-you |
| Filter | all · needs-you · open issues · open PRs · active |
| Persist | `UserDefaults`, alongside the other roster state |
| Never | a filter that hides a gate |

**Need**
- [ ] ordering + ties + empty rows unit-tested in `StateRules` (Foundation only, no app host)
- [ ] a gate shows under every filter, tested

<details><summary>Where</summary>

- order and predicate live in `app/Office/Model/StateRules.swift`, beside `grouped`/`moved`, so they test with no app host
- `RosterView` reads them; grouping by owner and pinning already exist and must survive both
- "a gate is never hidden" is a repo rule (`CLAUDE.md`), not a preference
</details>