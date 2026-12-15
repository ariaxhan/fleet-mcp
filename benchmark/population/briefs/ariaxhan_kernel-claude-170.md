Port the vault's commission/chronicle cycle into kernel as canonical JSON manifests, consistent with kernel.handoff/v1 and kernel.checkpoint/v1.

- kernel.commission/v1: goal, authority, scope, constraints, done-condition, escalation. Co-written via the interview recipe (companion issue). Not a PRD: authority + escalation semantics are first-class.
- kernel.chronicle/v1: honest end-of-session outcome record - attempted, changed, verified-live, failed, deferred. Enforced by a Stop-gate hook for source-changing sessions (I0.15: hooks, not honor system).
- Pipeline: chronicle -> agentdb learn -> next-session injection. This makes "the fences learn" mechanical, not marketing.