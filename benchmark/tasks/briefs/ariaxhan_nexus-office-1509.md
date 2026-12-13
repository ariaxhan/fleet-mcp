Owner: Nexus Office chat

## Goal
Write the operator guide for the new epic planner so a caller can plan, validate, publish and resume an epic without guessing commands.

## Approach
Parent: ariaxhan/nexus-office#1505. Execute the fully specified contract in Interpretation.

## Acceptance
- [ ] docs/epic-planner.md documents prompt, validate and publish commands and the plan fields, estimated complexity rubric, exact ownership and justified dependencies.
- [ ] The guide states that validation checks structure; a fresh execution proves brief quality. It explains resumable publication and preserves original parent acceptance.
- [ ] CHECK: python3.12 -m runner epic --help exits 0; every documented command matches runner/epic.py.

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
files: ["docs/epic-planner.md"]
constraints: ["No UI or SDK changes. No external research required. Preserve original requests and label implementation interpretation.", "Do not alter files outside docs/epic-planner.md."]
steps: ["Read runner/epic.py and runner/sdk_policy.py in /Users/slowember/Developer/Vaults/CodingVault/nexus-office.", "Create docs/epic-planner.md with owner ariaxhan/nexus-office#1505, concise commands, field schema/example, score rubric, dependency rules and partial-publication recovery.", "Run python3.12 -m runner epic --help; reconcile the guide with the actual flags and return the file plus command output."]
done: ["Guide exists, matches implemented CLI, and names explicit publication effects and recovery."]
resources: {"executor": "One bounded documentation agent; no coordination or design choices required.", "tools": ["Read local source and instructions", "Write docs/epic-planner.md", "Run python3.12 -m runner epic --help"]}

### Artifacts
- runner.epic/v1:3ce8dd10914d61ac4583b616bb747de557d4c0587abf7f2b1128b0bb7a2e80b2:guide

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
      "text": "docs/epic-planner.md documents prompt, validate and publish commands and the plan fields, estimated complexity rubric, exact ownership and justified dependencies."
    },
    {
      "done": false,
      "text": "The guide states that validation checks structure; a fresh execution proves brief quality. It explains resumable publication and preserves original parent acceptance."
    },
    {
      "done": false,
      "text": "CHECK: python3.12 -m runner epic --help exits 0; every documented command matches runner/epic.py."
    }
  ],
  "approach": "Parent: ariaxhan/nexus-office#1505. Execute the fully specified contract in Interpretation.",
  "artifacts": [
    "runner.epic/v1:3ce8dd10914d61ac4583b616bb747de557d4c0587abf7f2b1128b0bb7a2e80b2:guide"
  ],
  "dependencies": [],
  "evidence": [
    "https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_policy.py",
    "https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_binding.py",
    "Planner implementation available in canonical checkout runner/epic.py; read it to document/test its exact public contract."
  ],
  "goal": "Write the operator guide for the new epic planner so a caller can plan, validate, publish and resume an epic without guessing commands.",
  "interpretation": "context: {\"requirements\": [\"Original scope: Each subissue is fully specified (objective, acceptance, all context and files, constraints, definition of done) so the picking agent executes without reconstructing reality or deciding outside its slice.\", \"Use only the assigned file. Do not commit, publish, close or comment on issues; return artifacts and exact verification output to the coordinator.\"], \"prior_work\": [\"Runner DAG landed as 5d2ed2e; runner/workspace.py aliases runner_sdk.workspace. Host policy runner/sdk_policy.py configures split instructions. Existing dependency scheduling is unchanged.\"], \"evidence\": [\"https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_policy.py\", \"https://github.com/ariaxhan/nexus-office/blob/5d2ed2e/runner/sdk_binding.py\", \"Planner implementation available in canonical checkout runner/epic.py; read it to document/test its exact public contract.\"]}\nfiles: [\"docs/epic-planner.md\"]\nconstraints: [\"No UI or SDK changes. No external research required. Preserve original requests and label implementation interpretation.\", \"Do not alter files outside docs/epic-planner.md.\"]\nsteps: [\"Read runner/epic.py and runner/sdk_policy.py in /Users/slowember/Developer/Vaults/CodingVault/nexus-office.\", \"Create docs/epic-planner.md with owner ariaxhan/nexus-office#1505, concise commands, field schema/example, score rubric, dependency rules and partial-publication recovery.\", \"Run python3.12 -m runner epic --help; reconcile the guide with the actual flags and return the file plus command output.\"]\ndone: [\"Guide exists, matches implemented CLI, and names explicit publication effects and recovery.\"]\nresources: {\"executor\": \"One bounded documentation agent; no coordination or design choices required.\", \"tools\": [\"Read local source and instructions\", \"Write docs/epic-planner.md\", \"Run python3.12 -m runner epic --help\"]}",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Existing issue body, relayed request: https://github.com/ariaxhan/nexus-office/issues/1505; original conversation locator unavailable",
      "text": "## What\nAria asked Dec 5 21:49 PT: create a system where the runner is given a complex task and it calculates the complexity and splits it into an epic with subissues. The focus is full project planning: mapping out the job and appropriating the right resources, so each individual agent working on each subissue just does exactly what it is told, with no extra reasoning, coordinating, or figuring things out. It should just be super clear. This also means upping the overall quality on issues: frontload the work into the issues rather than making the agents that pick them up reconstruct reality from information we already have, or make complex decisions outside their narrow slice.\n\n## Scope\nBuild an epic planner into the runner. Given a complex task (an issue), the planner:\n\n- Calculates the complexity of the task (size, risk, files touched, dependencies, unknowns) and decides the split: how many subissues, and what each one owns.\n- Produces an epic (a parent issue) that states the overall objective and acceptance, and links the subissues.\n- Produces subissues that are fully specified, so the agent that picks one up just executes. Each subissue carries: the exact objective, acceptance checkboxes, all context it needs (the files, the prior work, the exact requirements, the evidence it should read), the constraints, and what done means. No reconstructing reality, no decisions outside its narrow slice.\n- Uses the DAG (#1503) to order subissues only where order actually matters (a subissue declares Depends on when it truly needs another subissue done first). Independent subissues run in parallel. The DAG is a tool for sequencing, not the focus; the focus is the planning quality.\n- Applies the brief bar already in our doctrine: a smaller model executes a subissue with zero interpretation.\n\n## Acceptance\n- [ ] A complex issue can be given to the planner and it returns an epic plus subissues, with a stated complexity calculation for the split.\n- [ ] Each subissue is fully specified (objective, acceptance, all context and files, constraints, definition of done) so the picking agent executes without reconstructing reality or deciding outside its slice.\n- [ ] The epic states the overall objective and acceptance and links every subissue.\n- [ ] Subissues declare Depends on only where order truly matters; independent subissues run in parallel (uses #1503 when it lands).\n- [ ] Verified live: a real complex issue is split by the planner, and a fresh agent executes a subissue with zero additional context and passes its acceptance.\n"
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Document the epic planner commands and recovery workflow"
}
```
<!-- /vaults.issue/v1 -->

</details>

