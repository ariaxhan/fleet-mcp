Owner: Nexus Office chat

## Goal
Add independent adversarial regression tests for the epic plan validator using only credential-free temporary fixtures.

## Approach
Parent: ariaxhan/nexus-office#1505. Execute the fully specified contract in Interpretation.

## Acceptance
- [ ] runner/tests/test_epic_contract.py tests duplicate ownership, cyclic prerequisites, unresolved unknowns, and uncovered parent acceptance rejection.
- [ ] A valid plan with two disjoint independent children passes and both dependency arrays remain empty.
- [ ] CHECK: python3.12 -m unittest runner.tests.test_epic_contract passes without network, credentials, production state or process launches.

<details>
<summary>Original requests and provenance</summary>

Source: Existing issue body, relayed request: https://github.com/ariaxhan/nexus-office/issues/1505; original conversation locator unavailable

> ## What
> Aria asked Dec 5 21:49 PT: create a system where the runner is given a complex task and it calculates the complexity and splits it into an epic with subissues. The focus is full project planning: mapping out the job and appropriating the right resources, so each individual agent working on each subissue just does exactly what it is told, with no extra reasoning, coordinating, or figuring things out. It should just be super clear. This also means upping the overall quality on issues: frontload the work into the issues rather than making the agents that pick them up reconstruct reality from information we already have, or make complex decisions outside their narrow slice.
> 
> ## Scope
> Build an epic planner into the runner. Given a complex task (an issue), the planner:
> 
> - Calculates the complexity of the task (size, risk, files touched, dependencies, unknowns) and decides the split: how many subissues, and what each one owns.
> - Produces an epic (a parent issue) that states the overall objective and acceptance, and links the subissues.
> - Produces subissues that are fully specified, so the agent that picks one up just executes. Each subissue carries: the exact objective, acceptance checkboxes, all context it needs (the files, the prior work, the exact requirements, the evidence it should read), the constraints, and what done means. No reconstructing reality, no decisions outside its narrow slice.
> - Uses the DAG (#1503) to order subissues only where order actually matters (a subissue declares Depends on when it truly needs another subissue done first). Independent subissues run in parallel. The DAG is a tool for sequencing, not the focus; the focus is the planning quality.
> - Applies the brief bar already in our doctrine: a smaller model executes a subissue with zero interpretation.
> 
> ## Acceptance
> - [ ] A complex issue can be given to the planner and it returns an epic plus subissues, with a stated complexity calculation for the split.
> - [ ] Each subissue is fully specified (objective, acceptance, all context and files, constraints, definition of done) so the picking agent executes without reconstructing reality or deciding outside its slice.
> - [ ] The epic states the overall objective and acceptance and links every subissue.
> - [ ] Subissues declare Depends on only where order truly matters; independent subissues run in parallel (uses #1503 when it lands).
> - [ ] Verified live: a real complex issue is split by the planner, and a fresh agent executes a subissue with zero additional context and passes its acceptance.
> 

Text SHA256: `e426176bce89f7f3ee5f81229af42f5a1ce75dcd38b891a207eea17eb6fa1820`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
context: {"requirements": ["Original scope: Each subissue is fully specified (objective, acceptance, all context and files, constraints, definition of done) so the picking agent executes without reconstructing reality or deciding outside its slice.", "Use only the assigned file. Do not commit, publish, close or comment on issues; return artifacts and exact verification output to the coordinator."], "prior_work": ["Runner DAG landed as 5d2ed2e; runner/workspace.py aliases runner_sdk.workspace. Host policy runner/sdk_policy.py configures split instructions. Existing dependency scheduling is unchanged."], "evidence": ["https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_policy.py", "https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_binding.py", "Planner implementation available in canonical checkout runner/epic.py; read it to document/test its exact public contract."]}
files: ["runner/tests/test_epic_contract.py"]
constraints: ["Standard library unittest only; never edit runner/epic.py or existing tests.", "Build fixture against exact schema in runner.epic.validate. No GitHub calls. No daemon or database mutation."]
steps: ["Read runner/epic.py validate function and runner/tests/test_epic.py for fixture conventions.", "Create a fully valid in-memory two-child plan fixture; independently mutate one invariant per test: overlapping files, child cycle, unresolved unknowns, parent acceptance coverage.", "Use assertRaises(ValueError) for invalid plans; validate the independent baseline succeeds; run the exact acceptance command and return output."]
done: ["All named scenarios verified by the exact isolated test command and only the owned test file changed."]
resources: {"executor": "One smaller bounded test-writing agent; steps and expected outcomes fixed.", "tools": ["Read local Python source and instructions", "Write runner/tests/test_epic_contract.py", "Run python3.12 -m unittest runner.tests.test_epic_contract"]}

### Artifacts
- runner.epic/v1:3ce8dd10914d61ac4583b616bb747de557d4c0587abf7f2b1128b0bb7a2e80b2:regressions

### Evidence
- https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_policy.py
- https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_binding.py
- Planner implementation available in canonical checkout runner/epic.py; read it to document/test its exact public contract.

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "runner/tests/test_epic_contract.py tests duplicate ownership, cyclic prerequisites, unresolved unknowns, and uncovered parent acceptance rejection."
    },
    {
      "done": false,
      "text": "A valid plan with two disjoint independent children passes and both dependency arrays remain empty."
    },
    {
      "done": false,
      "text": "CHECK: python3.12 -m unittest runner.tests.test_epic_contract passes without network, credentials, production state or process launches."
    }
  ],
  "approach": "Parent: ariaxhan/nexus-office#1505. Execute the fully specified contract in Interpretation.",
  "artifacts": [
    "runner.epic/v1:3ce8dd10914d61ac4583b616bb747de557d4c0587abf7f2b1128b0bb7a2e80b2:regressions"
  ],
  "dependencies": [],
  "evidence": [
    "https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_policy.py",
    "https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_binding.py",
    "Planner implementation available in canonical checkout runner/epic.py; read it to document/test its exact public contract."
  ],
  "goal": "Add independent adversarial regression tests for the epic plan validator using only credential-free temporary fixtures.",
  "interpretation": "context: {\"requirements\": [\"Original scope: Each subissue is fully specified (objective, acceptance, all context and files, constraints, definition of done) so the picking agent executes without reconstructing reality or deciding outside its slice.\", \"Use only the assigned file. Do not commit, publish, close or comment on issues; return artifacts and exact verification output to the coordinator.\"], \"prior_work\": [\"Runner DAG landed as 5d2ed2e; runner/workspace.py aliases runner_sdk.workspace. Host policy runner/sdk_policy.py configures split instructions. Existing dependency scheduling is unchanged.\"], \"evidence\": [\"https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_policy.py\", \"https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_binding.py\", \"Planner implementation available in canonical checkout runner/epic.py; read it to document/test its exact public contract.\"]}\nfiles: [\"runner/tests/test_epic_contract.py\"]\nconstraints: [\"Standard library unittest only; never edit runner/epic.py or existing tests.\", \"Build fixture against exact schema in runner.epic.validate. No GitHub calls. No daemon or database mutation.\"]\nsteps: [\"Read runner/epic.py validate function and runner/tests/test_epic.py for fixture conventions.\", \"Create a fully valid in-memory two-child plan fixture; independently mutate one invariant per test: overlapping files, child cycle, unresolved unknowns, parent acceptance coverage.\", \"Use assertRaises(ValueError) for invalid plans; validate the independent baseline succeeds; run the exact acceptance command and return output.\"]\ndone: [\"All named scenarios verified by the exact isolated test command and only the owned test file changed.\"]\nresources: {\"executor\": \"One smaller bounded test-writing agent; steps and expected outcomes fixed.\", \"tools\": [\"Read local Python source and instructions\", \"Write runner/tests/test_epic_contract.py\", \"Run python3.12 -m unittest runner.tests.test_epic_contract\"]}",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Existing issue body, relayed request: https://github.com/ariaxhan/nexus-office/issues/1505; original conversation locator unavailable",
      "text": "## What\nAria asked Dec 5 21:49 PT: create a system where the runner is given a complex task and it calculates the complexity and splits it into an epic with subissues. The focus is full project planning: mapping out the job and appropriating the right resources, so each individual agent working on each subissue just does exactly what it is told, with no extra reasoning, coordinating, or figuring things out. It should just be super clear. This also means upping the overall quality on issues: frontload the work into the issues rather than making the agents that pick them up reconstruct reality from information we already have, or make complex decisions outside their narrow slice.\n\n## Scope\nBuild an epic planner into the runner. Given a complex task (an issue), the planner:\n\n- Calculates the complexity of the task (size, risk, files touched, dependencies, unknowns) and decides the split: how many subissues, and what each one owns.\n- Produces an epic (a parent issue) that states the overall objective and acceptance, and links the subissues.\n- Produces subissues that are fully specified, so the agent that picks one up just executes. Each subissue carries: the exact objective, acceptance checkboxes, all context it needs (the files, the prior work, the exact requirements, the evidence it should read), the constraints, and what done means. No reconstructing reality, no decisions outside its narrow slice.\n- Uses the DAG (#1503) to order subissues only where order actually matters (a subissue declares Depends on when it truly needs another subissue done first). Independent subissues run in parallel. The DAG is a tool for sequencing, not the focus; the focus is the planning quality.\n- Applies the brief bar already in our doctrine: a smaller model executes a subissue with zero interpretation.\n\n## Acceptance\n- [ ] A complex issue can be given to the planner and it returns an epic plus subissues, with a stated complexity calculation for the split.\n- [ ] Each subissue is fully specified (objective, acceptance, all context and files, constraints, definition of done) so the picking agent executes without reconstructing reality or deciding outside its slice.\n- [ ] The epic states the overall objective and acceptance and links every subissue.\n- [ ] Subissues declare Depends on only where order truly matters; independent subissues run in parallel (uses #1503 when it lands).\n- [ ] Verified live: a real complex issue is split by the planner, and a fresh agent executes a subissue with zero additional context and passes its acceptance.\n"
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Verify epic planning rejects unsafe ownership and dependency briefs"
}
```
<!-- /vaults.issue/v1 -->

</details>

