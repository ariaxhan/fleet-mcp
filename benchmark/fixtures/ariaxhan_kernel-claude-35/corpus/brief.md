## Problem

Debugging and refactoring are both mixed into /kernel:ingest. The research phase searches for solutions before the problem is even understood. Diagnosis first, prescription second.

For **bugs**: the failing test/error is a symptom, not the root cause. Jumping to fix without diagnosis means you fix the symptom and miss the disease.

For **refactors**: understanding the current architecture, coupling, and blast radius before restructuring prevents "refactoring" that breaks 5 things to fix 1.

## What /kernel:diagnose does

### Bug Mode (default)
1. **Reproduce**: Read error output / failing test / stack trace
2. **Trace**: Follow call stack, check recent git changes (`git log --since="3 days"`)
3. **Isolate**: Run failing test in isolation, bisect if needed
4. **Hypothesize**: Form 2-3 hypotheses for root cause, test each
5. **Diagnose**: Produce structured diagnosis with root cause, affected files, blast radius
6. **Hand off**: Feed diagnosis into /kernel:ingest or /kernel:auto

### Refactor Mode (`/kernel:diagnose --refactor`)
1. **Map**: Identify all files/modules touched by the refactor target
2. **Trace dependencies**: Who calls this? Who depends on it? What breaks if it changes?
3. **Measure coupling**: How tangled is this code with the rest of the system?
4. **Identify risks**: What are the edge cases in the current implementation?
5. **Diagnose**: Produce restructuring plan with safety constraints
6. **Hand off**: Feed plan into /kernel:ingest with pre-identified scope

### Output Format

```yaml
diagnosis:
  mode: bug|refactor
  root_cause: "X happens because Y"
  affected_files:
    - path: src/foo.ts
      role: origin  # where the bug lives / refactor starts
    - path: src/bar.ts  
      role: downstream  # affected by the change
  blast_radius: 3 files
  hypotheses_tested:
    - "Memory leak in handler" → REJECTED (heap stable)
    - "Race condition in async init" → CONFIRMED (repro with concurrent calls)
  recommended_approach: "Fix the race condition with a mutex, not a retry"
  tier: 1  # based on blast radius
```

## Why separate from ingest?

The debug skill exists but no command orchestrates it. Mixing diagnosis with implementation means the surgeon starts cutting before the X-ray. `/kernel:diagnose` is the X-ray.

This also provides **telemetry value** (#30): tracking diagnosis→fix pipelines shows which types of bugs recur, how accurate diagnoses are, and whether bisection or trace is more effective.

## Skills loaded
- debug (systematic debugging methodology)
- testing (for reproduction + isolation)
- architecture (for refactor dependency mapping)

## Done when

- [ ] commands/diagnose.md created with dual-mode workflow
- [ ] Registered in plugin.json commands array
- [ ] Bug mode: reproduce → trace → isolate → hypothesize → diagnose → handoff
- [ ] Refactor mode: map → trace deps → measure coupling → risks → diagnose → handoff
- [ ] Structured YAML diagnosis output
- [ ] Telemetry: records diagnosis event to events table (#30)
- [ ] Integrates with /kernel:ingest for handoff

---

## GitHub Integration Update (#49)

Diagnosis output posted as a **comment on the relevant GitHub Issue** instead of standalone file. If no issue exists, creates one. This threads diagnosis directly with the fix.
