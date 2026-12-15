## 9-Gate Safety Chain

Upgrade the validator agent from a flat checklist to a 9-gate progressive safety chain. Each gate must hold before the next runs. First failure terminates — no wasted work.

### The 9 Gates

| # | Gate | What it checks |
|---|------|---------------|
| 1 | Isolation | Work on feature branch, never on main directly |
| 2 | Atomic commits | One logical change per commit, individually revertable |
| 3 | Lint | Zero warnings (ruff, eslint, shellcheck, etc.) |
| 4 | Type check | Zero errors (mypy, tsc, etc. — project-dependent) |
| 5 | Tests | All existing tests pass; new code has new tests |
| 6 | Security scan | semgrep + secret scanner: zero findings |
| 7 | Adversarial review | 11-phase review; confidence >= 0.80 |
| 8 | Human gate | No merge without explicit human approval |
| 9 | Post-commit check | Verify no regressions after merge |

### Progressive Build
- **Phase 1** (now): Gates 1–6 automated in validator
- **Phase 2**: Gate 7 wired to 11-phase reviewer (depends on review upgrade)
- **Phase 3**: Gate 9 added (post-merge monitoring concept)
- Gate 8 is always manual — the system never merges autonomously

### Fail-Fast Behavior
```
gate_1 PASS → gate_2 PASS → gate_3 FAIL → STOP
                                          ↓
                              Report: "Gate 3 (lint) failed: 2 warnings in hooks/scripts/session-end.sh"
                              Suggestion: "Run: shellcheck hooks/scripts/session-end.sh"
```

### Output (JSON)
```json
{
  "gates_passed": 5,
  "gates_total": 9,
  "failed_gate": 6,
  "failure": "Security scan found 1 finding: hardcoded API key pattern in config.sh",
  "gates": [
    {"id": 1, "name": "isolation", "status": "PASS"},
    {"id": 2, "name": "atomic_commits", "status": "PASS"},
    "..."
  ]
}
```

### Implementation
- Update `agents/validator.md` with 9-gate protocol
- Update `commands/validate.md` to run gates sequentially
- Store gate results in AgentDB telemetry

### Part of
- #88 autonomous hardening epic
- Gate 7 depends on 11-phase review upgrade