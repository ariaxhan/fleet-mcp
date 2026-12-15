## 11-Phase Adversarial Review Protocol

Upgrade the reviewer agent from unstructured code review to a rigid 11-phase protocol where each phase produces a PASS/FAIL with evidence. Final verdict is a weighted confidence score, not vibes.

### The 11 Phases

| # | Phase | What it checks |
|---|-------|---------------|
| 1 | Checkpoint | All prior stages completed — files exist, commits present |
| 2 | Big 5 | Lint clean, types pass, scope correct, tests pass, no secrets |
| 3 | Scope | `git diff` only touches contract files — no scope creep |
| 4 | Smoke | Does the change do what the task asks — basic functionality |
| 5 | Edge cases | Boundary values, null inputs, empty collections, max sizes |
| 6 | Error paths | Exception handling, timeout behavior, retry logic |
| 7 | Regression | Existing tests still pass, no behavioral changes outside scope |
| 8 | Security | semgrep findings, secret scan, injection vectors |
| 9 | Contract | All acceptance criteria met with evidence |
| 10 | Mutation | Would removing this line break a test? Test quality check |
| 11 | Solution | Overall: is this the right approach for the problem? |

### Confidence Formula

```
confidence = (
  0.15 * big5_pass +
  0.15 * scope_clean +
  0.20 * tests_pass_rate +
  0.15 * edge_case_coverage +
  0.15 * security_clean +
  0.10 * contract_met +
  0.10 * mutation_resilience
)
```

- `>= 0.80`: APPROVE
- `0.60–0.79`: APPROVE with findings
- `< 0.60`: REJECT with reasons

### Verdict Output (JSON)

```json
{
  "confidence": 0.82,
  "verdict": "APPROVE",
  "phases": {"big5": "PASS", "scope": "PASS", "smoke": "PASS", "...": "..."},
  "findings": [{"phase": "edge_cases", "severity": "low", "detail": "no test for empty list"}],
  "recommendation": "Approve with minor: add empty list test"
}
```

### Implementation
- Update `agents/reviewer.md` with 11-phase protocol
- Update `commands/review.md` to consume structured verdict
- Store verdicts in AgentDB (new table or telemetry event)
- First FAIL terminates — don't waste tokens on later phases

### Depends on
- Existing reviewer agent (shipped)
- AgentDB telemetry events (#43 — shipped)

### Part of
- #88 autonomous hardening epic
- Complements #68 R-factor scoring