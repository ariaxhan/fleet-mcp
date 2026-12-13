# Fleet Status full build, issue 22

Goal: signed sidecar flight and job observations drive live Fleet Status.
Constraints: personal corpus only; G0 and G1 GO; core 17 landed; no deploy or push in this lane.
Inputs: registered machines, principal-owned preflight accounts, durable connector jobs and ordered changes.
Outputs: full Fleet tools, scoped job pagination, resumable waits and per-need preflight results.
Done when: tests, types, dry build and actual Worker HTTP acceptance pass; commit handed to trusted runner.

Decision: extend the existing namespace WaitHub, use authoritative D1 jobs and transactional feed/outbox triggers.
Alternative: a second Fleet implementation would duplicate the core and leave competing paths.
Alternative: client polling would lose the event-driven contract.

Wait windows stay bounded; registration and target transitions survive reconnect and hub restart.
Outbox delivery retries independently of committed state. Local probe jobs require matching fresh observations.
Server checks run independently of sidecar availability. Unknown affects only explicitly requested needs.

Prior attempt: stopped on historical NO-GO; current g1-verdict-r2.md supersedes it.
Prior attempt log/checkpoint directory is absent in this lane; no prior effects were replayed.
Local shadow enqueue failed before wait edits because its queue resolved inside the copied root.
No local model output was applied or graded. Failure recorded in docs/fleet-status/acceptance.md.

Recovery: preserved commit restored onto current main; MCP conflict resolved by retaining Fleet, Handoff and Issue resources.
Fresh repo checks and Worker HTTP receipt are recorded in docs/fleet-status/acceptance.md.
