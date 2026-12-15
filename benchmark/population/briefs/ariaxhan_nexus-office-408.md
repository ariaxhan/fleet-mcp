**DECIDED — Aria, 2026-10-17: "do use code mode."** This is decided work, not a proposal.

## The change
Lane tool-calls move to the Code Mode pattern: instead of the model consuming raw tool results one call at a time (every payload lands in context), the agent (1) searches a typed API surface for the operations it needs, (2) writes code that executes against those APIs inside a sandbox, and (3) only the code's results enter the model's context.

## First target
The coordinator's GitHub read chores — the fleet's highest-frequency read path (issue/PR/check polling and state reads that today burn context on raw API payloads).

## Rollout is measured, the decision is not
- Baseline first: tokens per completed task on the current stack, same workload, recorded on this issue.
- Then the same workload through the Code Mode path; tokens per completed task compared, with completion rate and error rate alongside.
- The measurement decides the rollout ORDER to further lane classes — never whether. Any class whose numbers regress stays on the old path with the evidence recorded here.

## Relationship to the harness adoption
Filed alongside the harness issue (Flue/Pi class). Flue's Workers target ships Cloudflare's Code Mode package; on the Node target the same pattern runs through its sandbox. The GitHub read-chore lane is the shared first step of both adoptions: Code Mode inside it, measured, then the lane itself is the harness trial's subject.

Owner: Nexus Office chat. Completion surface: before/after measurements posted here per lane class, starting with the GitHub read chores.
