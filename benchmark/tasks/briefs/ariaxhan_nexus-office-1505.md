Owner: Nexus Office chat

## Goal
Epic planner: split a complex task into an epic with fully-specified subissues

## Approach
Epic plan; independently executable slices: ariaxhan/nexus-office#1509, ariaxhan/nexus-office#1510

## Dependencies
Depends on ariaxhan/nexus-office#1509
Depends on ariaxhan/nexus-office#1510

## Acceptance
- [ ] A complex issue can be given to the planner and it returns an epic plus subissues, with a stated complexity calculation for the split.
- [ ] Each subissue is fully specified (objective, acceptance, all context and files, constraints, definition of done) so the picking agent executes without reconstructing reality or deciding outside its slice.
- [ ] The epic states the overall objective and acceptance and links every subissue.
- [ ] Subissues declare Depends on only where order truly matters; independent subissues run in parallel (uses #1503 when it lands).
- [ ] Verified live: a real complex issue is split by the planner, and a fresh agent executes a subissue with zero additional context and passes its acceptance.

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
Legacy issue migration; complete original body retained verbatim.

### Artifacts
- https://github.com/ariaxhan/nexus-office/issues/1509
- https://github.com/ariaxhan/nexus-office/issues/1510

### Evidence
- Complexity calculation: {"calculation": 7, "dependencies": {"evidence": "Guide and regression slices consume the existing planner mechanism. Neither consumes the other; both run in parallel.", "score": 0}, "files": {"evidence": "Mechanism touches runner/epic.py, host CLI/policy/binding and tests. Remaining slices own docs/epic-planner.md and runner/tests/test_epic_contract.py with no overlap.", "score": 2}, "risk": {"evidence": "GitHub publication changes real issue bodies; canonical issue_record.py checks stale body and exact readback. Validation and publication receipts guard partial failure.", "score": 2}, "size": {"evidence": "Five acceptance conditions span planning, publication, DAG and fresh execution; mechanism is implemented in runner/epic.py during this attempt; remaining operator guide and independent regressions are separate deliverables.", "score": 2}, "split_rationale": "Estimated 7/15, moderate multi-surface task. Core mechanism prepared in coordinator slice; two remaining independently shippable guide and adversarial verification slices need distinct resources and no sequencing. Full parent acceptance stays unchanged.", "unknowns": {"evidence": "Resolved source ownership by reading runner/workspace.py and sdk_binding.py: host owns policy; installed SDK already provides #1503 DAG. No SDK or device work required.", "resolved": true, "score": 1}}
- Overall planned acceptance: ["A complex issue can be given to the planner and it returns an epic plus subissues, with a stated complexity calculation for the split.", "Each subissue is fully specified (objective, acceptance, all context and files, constraints, definition of done) so the picking agent executes without reconstructing reality or deciding outside its slice.", "The epic states the overall objective and acceptance and links every subissue.", "Subissues declare Depends on only where order truly matters; independent subissues run in parallel (uses #1503 when it lands).", "Verified live: a real complex issue is split by the planner, and a fresh agent executes a subissue with zero additional context and passes its acceptance."]

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "A complex issue can be given to the planner and it returns an epic plus subissues, with a stated complexity calculation for the split."
    },
    {
      "done": false,
      "text": "Each subissue is fully specified (objective, acceptance, all context and files, constraints, definition of done) so the picking agent executes without reconstructing reality or deciding outside its slice."
    },
    {
      "done": false,
      "text": "The epic states the overall objective and acceptance and links every subissue."
    },
    {
      "done": false,
      "text": "Subissues declare Depends on only where order truly matters; independent subissues run in parallel (uses #1503 when it lands)."
    },
    {
      "done": false,
      "text": "Verified live: a real complex issue is split by the planner, and a fresh agent executes a subissue with zero additional context and passes its acceptance."
    }
  ],
  "approach": "Epic plan; independently executable slices: ariaxhan/nexus-office#1509, ariaxhan/nexus-office#1510",
  "artifacts": [
    "https://github.com/ariaxhan/nexus-office/issues/1509",
    "https://github.com/ariaxhan/nexus-office/issues/1510"
  ],
  "dependencies": [
    "Depends on ariaxhan/nexus-office#1509",
    "Depends on ariaxhan/nexus-office#1510"
  ],
  "evidence": [
    "Complexity calculation: {\"calculation\": 7, \"dependencies\": {\"evidence\": \"Guide and regression slices consume the existing planner mechanism. Neither consumes the other; both run in parallel.\", \"score\": 0}, \"files\": {\"evidence\": \"Mechanism touches runner/epic.py, host CLI/policy/binding and tests. Remaining slices own docs/epic-planner.md and runner/tests/test_epic_contract.py with no overlap.\", \"score\": 2}, \"risk\": {\"evidence\": \"GitHub publication changes real issue bodies; canonical issue_record.py checks stale body and exact readback. Validation and publication receipts guard partial failure.\", \"score\": 2}, \"size\": {\"evidence\": \"Five acceptance conditions span planning, publication, DAG and fresh execution; mechanism is implemented in runner/epic.py during this attempt; remaining operator guide and independent regressions are separate deliverables.\", \"score\": 2}, \"split_rationale\": \"Estimated 7/15, moderate multi-surface task. Core mechanism prepared in coordinator slice; two remaining independently shippable guide and adversarial verification slices need distinct resources and no sequencing. Full parent acceptance stays unchanged.\", \"unknowns\": {\"evidence\": \"Resolved source ownership by reading runner/workspace.py and sdk_binding.py: host owns policy; installed SDK already provides #1503 DAG. No SDK or device work required.\", \"resolved\": true, \"score\": 1}}",
    "Overall planned acceptance: [\"A complex issue can be given to the planner and it returns an epic plus subissues, with a stated complexity calculation for the split.\", \"Each subissue is fully specified (objective, acceptance, all context and files, constraints, definition of done) so the picking agent executes without reconstructing reality or deciding outside its slice.\", \"The epic states the overall objective and acceptance and links every subissue.\", \"Subissues declare Depends on only where order truly matters; independent subissues run in parallel (uses #1503 when it lands).\", \"Verified live: a real complex issue is split by the planner, and a fresh agent executes a subissue with zero additional context and passes its acceptance.\"]"
  ],
  "goal": "Epic planner: split a complex task into an epic with fully-specified subissues",
  "interpretation": "Legacy issue migration; complete original body retained verbatim.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Existing issue body, relayed request: https://github.com/ariaxhan/nexus-office/issues/1505; original conversation locator unavailable",
      "text": "## What\nAria asked Dec 5 21:49 PT: create a system where the runner is given a complex task and it calculates the complexity and splits it into an epic with subissues. The focus is full project planning: mapping out the job and appropriating the right resources, so each individual agent working on each subissue just does exactly what it is told, with no extra reasoning, coordinating, or figuring things out. It should just be super clear. This also means upping the overall quality on issues: frontload the work into the issues rather than making the agents that pick them up reconstruct reality from information we already have, or make complex decisions outside their narrow slice.\n\n## Scope\nBuild an epic planner into the runner. Given a complex task (an issue), the planner:\n\n- Calculates the complexity of the task (size, risk, files touched, dependencies, unknowns) and decides the split: how many subissues, and what each one owns.\n- Produces an epic (a parent issue) that states the overall objective and acceptance, and links the subissues.\n- Produces subissues that are fully specified, so the agent that picks one up just executes. Each subissue carries: the exact objective, acceptance checkboxes, all context it needs (the files, the prior work, the exact requirements, the evidence it should read), the constraints, and what done means. No reconstructing reality, no decisions outside its narrow slice.\n- Uses the DAG (#1503) to order subissues only where order actually matters (a subissue declares Depends on when it truly needs another subissue done first). Independent subissues run in parallel. The DAG is a tool for sequencing, not the focus; the focus is the planning quality.\n- Applies the brief bar already in our doctrine: a smaller model executes a subissue with zero interpretation.\n\n## Acceptance\n- [ ] A complex issue can be given to the planner and it returns an epic plus subissues, with a stated complexity calculation for the split.\n- [ ] Each subissue is fully specified (objective, acceptance, all context and files, constraints, definition of done) so the picking agent executes without reconstructing reality or deciding outside its slice.\n- [ ] The epic states the overall objective and acceptance and links every subissue.\n- [ ] Subissues declare Depends on only where order truly matters; independent subissues run in parallel (uses #1503 when it lands).\n- [ ] Verified live: a real complex issue is split by the planner, and a fresh agent executes a subissue with zero additional context and passes its acceptance.\n"
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Epic planner: split a complex task into an epic with fully-specified subissues"
}
```
<!-- /vaults.issue/v1 -->

</details>

