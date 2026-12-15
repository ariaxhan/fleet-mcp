## What should be built?

**Scope note up front:** this issue deliberately excludes `self-improve.yml`,
`research-scout.yml`, and `maintenance.yml` — those three are under active repair in #273 (CI
auth outage). Don't touch those files from this issue; it would collide with that fix.

`.github/workflows/claude.yml` and `.github/workflows/test-autofix.yml` both grant
`contents: write, pull-requests: write, issues: write, id-token: write` at the **workflow**
level (inherited by every job in the file) and have no `concurrency` group, no job-level
`timeout-minutes`, and no cap on agent turns for the Claude invocation.

Current (Nov/Dec 2026) guidance for agentic GitHub Actions workflows, cross-checked across
several independent write-ups, converges on: set `permissions: {}` at the workflow level and
grant each job only what it actually needs; add a `concurrency` group keyed to the triggering
issue/PR/commit so one issue can't stack N parallel runs; add a job-level `timeout-minutes`; and
cap agent turns (e.g. `claude_args: --max-turns N`) so a confused run fails loudly instead of
looping to the cost ceiling.

This matters concretely here, not just in theory: `claude.yml` triggers on issues labeled
`claude` — and this very research-scout run creates issues labeled `claude` as part of its
normal operation (see `research-scout.yml` step 4), which is exactly how `claude.yml` gets
invoked. Two auto-triggered runs landing on overlapping work at once currently has no mechanical
guard — only the governance prose in `CLAUDE.md`'s `<git><wip>` rule ("one write cycle in flight
on a shared tree"), which invariant I0.15 explicitly says isn't sufficient for anything that
matters: "the agent cannot reliably bypass its own rules, but the hook can."

`.github/workflows/test-autofix.yml` already has a good in-repo pattern to copy: its `gate` job
scopes `permissions: {actions: read, contents: read}` at the job level instead of inheriting the
workflow-level grant — the `autofix` job in the same file doesn't do this yet. Use that as the
template rather than inventing a new pattern.

`.github/workflows/hol-plugin-scanner.yml` is already minimal and read-only; it doesn't need
this.

## Files likely affected

- `.github/workflows/claude.yml`
- `.github/workflows/test-autofix.yml`

## Scope

Small (1-2 files)

## Done when

- [ ] Both workflows set `permissions: {}` at the top level; each job declares only the
      permissions it actually uses (mirror `test-autofix.yml`'s existing `gate` job)
- [ ] Both workflows add a `concurrency` group scoped to the triggering issue/PR/commit (decide
      and document whether `cancel-in-progress: true` is safe for test-autofix, since cancelling
      a half-applied fix mid-flight could leave a dirty branch — it may need queueing instead of
      cancelling)
- [ ] Both workflows add a job-level `timeout-minutes`
- [ ] The Claude invocation in both workflows caps agent turns so a stuck run fails loudly
      instead of running to the cost ceiling
- [ ] `self-improve.yml`, `research-scout.yml`, and `maintenance.yml` are explicitly untouched by
      this issue (tracked separately under #273)

## Additional context

Sources (Nov/Dec 2026 agentic-CI best practice write-ups): ajayk.sh "How to Run an AI Coding
Agent in GitHub Actions Safely"; triumphoid.com "AI Agents In GitHub CI/CD: What Works And What
Does Not."
