## What should be built?

This is a research task per KERNEL's own philosophy ("research proves solutions before coding")
— it should produce a doc and a recommendation, not a code change.

Claude Code's native **Agent Teams** primitive (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS`, docs at
code.claude.com/docs/en/agent-teams) gives teammates a shared task list plus *direct* inter-agent
messaging through a mailbox — teammates claim tasks and message each other without routing
through a lead. That's structurally different from KERNEL's current coordination model
(`agents/lane-worker.md` + AgentDB contracts + a single merge authority, see `<git><wip>`): lanes
today are blind to each other until the adversary's coordination phase catches overlap or
duplication *after the fact*.

KERNEL's own `agents/adversary.md` already treats coordination as the single biggest quality
risk it checks (phase id="coordination" priority="0"), citing "H093: Coordination failures are
4.3x more impactful than code quality (52.5% of hit impact)." Fresh external research backs the
same conclusion from a different angle: a Nov 2026 MAST-taxonomy study of 1,600+ multi-agent
traces found ~79% of failures came from specification/design issues plus inter-agent
misalignment, concluding "the dominant risk is coordination, not detection quality." That is
exactly the failure class Agent Teams' direct messaging targets, and KERNEL doesn't use it or
have a documented opinion on it (zero hits for "agent team" in the repo).

Caution, also grounded in KERNEL's own evidence: invariant I0.14 is rightly wary of parallel-agent
primitives (worktree-per-agent reflex caused ref-lock races — 60 worktree branches / 949 commits
/ zero merges is the cited failure). Agent Teams is experimental, off by default upstream, and at
least one independent review warns it "wastes tokens" on work too light to need it. So: research
first, exactly as KERNEL's own flow prescribes.

Spawn the deep-diver agent (`agents/deep-diver.md`) to produce a failure-mode map at
`_meta/research/` comparing:
1. Current lane-worker/AgentDB coordination's actual logged coordination failures (check AgentDB
   verdict history and `_meta/reports/` for past "coordination" FAILs)
2. What Agent Teams' shared-task-list + direct-mailbox model would plausibly have caught or
   prevented for those same cases
3. Token/complexity cost at KERNEL's typical lane scale (2-4 concurrent lanes, not large swarms)

Output a PROCEED / REVISE / RETHINK-style recommendation with evidence, matching the
`skills/tearitapart/SKILL.md` verdict shape.

## Files likely affected

- `_meta/research/agent-teams-coordination-2026-12.md` (new)
- `skills/orchestration/SKILL.md` (only if the verdict is PROCEED — not in scope for this issue)

## Scope

Small (1-2 files) — this is a research deliverable, not a code change.

## Done when

- [ ] `_meta/research/` doc exists comparing AgentDB-contract coordination vs native Agent Teams
      messaging against KERNEL's own actual logged coordination-failure patterns (not generic
      feature comparison)
- [ ] Doc states a clear PROCEED/REVISE/RETHINK-style recommendation with the evidence behind it
- [ ] No production code changed by this issue — a follow-up issue is filed only if the
      recommendation is PROCEED

## Additional context

Sources: code.claude.com/docs/en/agent-teams; alexop.dev "From Tasks to Swarms: Agent Teams in
Claude Code"; fastero.com "Claude Code Agent Teams: how they work... and when they waste
tokens"; MAST multi-agent failure taxonomy (arxiv 2610.32060) and the agent-to-agent failure
taxonomy for private-state systems (arxiv 2610.19342).
