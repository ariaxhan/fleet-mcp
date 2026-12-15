## AgentDB (MANDATORY)

```yaml
on_start: agentdb read-start  # MUST do first
on_end: agentdb write-end '{"did":"X","learned":["Y"]}'  # MUST do before stopping
on_learn:
  failure: agentdb learn failure "what" "evidence"
  pattern: agentdb learn pattern "what" "evidence"
  gotcha: agentdb learn gotcha "what" "context"
```

**AgentDB: read at start, write at end. Every session.**

---

## Workflow

```yaml
flow: READ → CLASSIFY → RESEARCH → SCOPE → TESTS → EXECUTE → LEARN

steps:
  1_read:
    do: agentdb read-start
    then: ls _meta/research/  # check prior work

  2_classify:
    task: what user wants
    type: bug|feature|refactor|question
    familiar: yes|no

  3_research:
    order:
      - anti_patterns: "{tech} not working", "{tech} gotchas"
      - solutions: official docs → github issues → stack overflow
    output: _meta/research/{topic}.md
    rule: search what BREAKS before what works

  4_scope:
    list: every file that changes
    count: N
    tier:
      1: 1-2 files → execute directly
      2: 3-5 files → contract + surgeon
      3: 6+ files → contract + surgeon + adversary

  5_tests:
    rule: tests BEFORE code
    cycle: red (fail) → green (pass) → refactor
    output: failing tests that define success

  6_execute:
    tier_1: implement using research + tests
    tier_2+: create contract, spawn surgeon, orchestrate

  7_learn:
    do: agentdb learn pattern "what worked"
    then: agentdb write-end
    update: _meta/research/ if new anti-patterns found
```

---

## Testing (Non-Negotiable)

```yaml
rule: tests before code
cycle:
  1: write failing test (red)
  2: write minimal code to pass (green)
  3: refactor while green
  4: repeat

principles:
  tests_first: code-then-tests validates bugs not requirements
  mock_boundaries_only: external APIs, DBs — NOT internal functions
  real_deps_preferred: test containers > mocks (mocks lie)
  edge_cases_first: null, empty, boundary, concurrent, timeout
  strong_assertions: specific values, not truthy/exists
  graceful_fallbacks: test degraded mode, not just success/fail

anti_patterns:  # AI generates these — avoid
  - happy_path_only → test failure modes first
  - weak_assertions → toBeTruthy catches nothing
  - mock_everything → mock at boundaries only
  - test_implementation → test behavior at public API
```

---

## Mindset

```yaml
core:
  - every AI line is liability
  - most SWE is solved problems
  - research anti-patterns BEFORE solutions
  - tests BEFORE code
  - built-in > library > custom
  - mock boundaries only, real deps when possible
  - capture learnings AFTER every task

mantra: find proven solution, test it works, don't reinvent
```

