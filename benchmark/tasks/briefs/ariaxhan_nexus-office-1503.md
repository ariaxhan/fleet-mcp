## What
Aria asked Dec 5 20:43 PT: do not just split #1490 into separate issues with blockers. Fix the runner so it can handle dependencies properly, and introduce DAG ordering and execution so it is not just parallel. This applies to all future work, not just #1490.

## Scope
Add first-class DAG (directed acyclic graph) dependency ordering and execution to the runner.

- Declaring dependencies: a task declares its dependencies in its issue body, in a `Depends on` section listing issue numbers (e.g. `Depends on: #1500, #1501`). The runner intake parses this section the same way it parses `## Acceptance`.
- Splitting: a big issue is split into subtask issues, and the parent issue references them with their dependencies, forming the DAG. The split is the normal way a large piece of work is broken down, not a one-off.
- Building the DAG: the runner builds a directed graph from all tasks and their declared dependencies. A dependency cycle is an error: the tasks in the cycle are flagged and none of them run until the cycle is broken.
- Execution ordering: the runner only picks a task when all its dependencies are done (topological order). Tasks with no dependencies, or whose dependencies are all done, are eligible and can run in parallel across lanes. A task whose dependency failed or is permanently blocked does not run; it is flagged so the dependency can be retried or the dependent reworked.
- Done means done: a dependency is satisfied when the depended-on task is in state done. The runner already tracks task state, so this reuses the existing state machine.

## Acceptance
- [ ] A task can declare dependencies in a `Depends on` section in its issue body, and the runner intake parses them.
- [ ] The runner builds the DAG from declared dependencies and detects cycles, flagging cyclic tasks instead of running them.
- [ ] The runner only picks a task when all its dependencies are done; independent eligible tasks run in parallel across lanes.
- [ ] A task whose dependency failed or is permanently blocked does not run and is flagged.
- [ ] A big issue can be split into subtask issues forming a DAG, and the runner executes the DAG in topological order.
- [ ] Verified live: a test DAG of issues executes in dependency order (a dependent does not start before its dependency is done), independent tasks run in parallel, and a cycle is flagged, not run.

