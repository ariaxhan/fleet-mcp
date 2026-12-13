## Context

Aria asked to verify that runner queueing and resuming works. The runner queues tasks and resumes work across interruptions (restarts, lane preemption). This is a verification issue, not a feature: prove it works, or find the breaks.

## Scope

Exercise the queue (enqueue a batch of tasks, confirm ordering, priority, and lane caps are honored), interrupt a running task (runner restart or preemption), and confirm it resumes correctly: no lost work, no duplicated completed steps, no dropped task. Use the tasks/attempts record as evidence.

## Acceptance

- [ ] A batch of queued tasks runs in priority order within lane caps (evidence from the tasks/attempts record)
- [ ] A task interrupted mid-run (runner restart or preemption) resumes without losing completed work, without duplicating completed steps, and without dropping the task
- [ ] Every finding (pass or break) is recorded in this issue with evidence; any break found gets a fix in this issue or a filed follow-up issue linked here
- [ ] Verified against the live runner (com.nexus.runner), not a mock

