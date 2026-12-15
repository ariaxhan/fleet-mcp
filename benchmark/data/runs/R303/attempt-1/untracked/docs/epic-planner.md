# Epic planner operator guide

Owner: ariaxhan/nexus-office#1505 · Nexus Office chat

Implementation interpretation: this guide describes `runner/epic.py` and the split policy in `runner/sdk_policy.py`. Original parent requests remain authoritative; planning adds execution instructions, not replacement scope.

## Commands

Run from the nexus-office checkout with Python 3.12 and runner dependencies installed:

```sh
python3.12 -m runner epic --help
python3.12 -m runner epic prompt ariaxhan/nexus-office#1505 > epic-prompt.txt
python3.12 -m runner epic validate PLAN.json
python3.12 -m runner epic publish PLAN.json
```

- `prompt REF`: reads the source issue and resolves its repository path; prints a planning prompt containing the source issue and exact schema. It does not generate `PLAN.json` or publish issues. Give the prompt to the planner; save its researched JSON plan as `PLAN.json`.
- `validate FILE`: local JSON/structure validation; prints `{"valid": true, "order": [...]}` on success. `order` is a topological ordering, not a requirement to execute independent children serially.
- `publish FILE`: explicit GitHub writes; validates, creates children, then updates the existing parent. Prints JSON containing publication state and `receipt` path. There are no dry-run, force, or resume flags.
- `python3.12 -m runner.epic` exposes the same subcommands (the generated prompt uses this spelling).
- `prompt` and `publish` require the canonical workspace `vaults-issue-writing/scripts/issue_record.py`, repository mapping and authenticated GitHub access. `validate` needs none of those services.

If one session suffices, execute the task instead of splitting. Otherwise research repository instructions, primary files, prior issues, PRs and commits; settle design choices and unknowns before handing off 2–5 independently shippable slices.

## Plan contract

Objects require exactly the listed fields; extra or missing fields fail validation. Text must be meaningful and nonblank; standalone `tbd`, `todo`, `unknown`, `n/a` are rejected. All text arrays are nonempty; only `depends_on` may be empty.

| Plan field | Contract |
| --- | --- |
| `parent` | Existing `owner/repo#number`; positive issue number. |
| `objective` | Overall objective, retaining the original intent. Publication sets the parent's goal to this value. |
| `acceptance` | 1–5 strings, exactly the parent's original acceptance texts in their original order. Publication checks equality; local validation does not fetch the parent. |
| `complexity` | Five dimension objects, `calculation`, `split_rationale`; schema below. |
| `children` | 2–5 child objects; every parent acceptance condition must be covered. |

| Child field | Contract |
| --- | --- |
| `id` | Unique identifier matching `[a-z][a-z0-9_-]*`. |
| `title`, `objective` | Concrete issue title and exact bounded objective. |
| `repo` | `owner/repo`; must match the parent repository, case-insensitively. Cross-repository publication is unsupported in v1. |
| `acceptance` | 1–5 strings; at least one contains `CHECK:` and should name the exact verification command or URL and expected result. |
| `context` | Exactly `requirements`, `evidence`, `prior_work`, each a nonempty string array. Include requirements, pinned primary evidence, relevant prior work and resolved design choices. State evidenced absence where applicable. |
| `files` | Nonempty array of exact normalized relative file paths. No absolute paths, `..`, globs, backslashes or shared ownership. A file may occur only once across the entire plan. |
| `constraints` | Nonempty string array of boundaries and prohibited changes. |
| `steps` | Nonempty string array: chosen mechanism, ordered implementation instructions, commands and expected results. |
| `done` | Nonempty string array defining completion and required evidence. |
| `resources` | Exactly `executor` (meaningful string) and `tools` (nonempty string array); specify the execution resource and tools needed. |
| `depends_on` | Array of exactly `{ "id": "child_id", "reason": "Concrete prerequisite" }` objects; `[]` means parallel. |
| `covers` | Nonempty array of 1-based integer indices into parent `acceptance`; union across children must cover every condition. |

Exact ownership applies to modifications; include read-only evidence in `context`. Put all decisions inside the child's brief: a smaller model must execute from that body alone, without reconstructing history, coordinating ownership or choosing mechanisms.

## Estimated complexity

These scores are estimates, not measurements. The implemented rubric is identical for each dimension: **0 none, 1 low, 2 moderate, 3 high**. No numeric threshold automatically determines the number of children.

| Dimension | Evidence to assess |
| --- | --- |
| `size` | Work volume and breadth of required behavior. |
| `risk` | Failure impact and verification difficulty. |
| `files` | Exact file scope and affected surfaces. |
| `dependencies` | Genuine prerequisite relationships. |
| `unknowns` | Research/design uncertainty and how it was resolved. |

Each dimension requires integer `score` and concrete `evidence`. `unknowns` additionally requires literal `"resolved": true` with resolution evidence. `calculation` must equal the five scores' sum (0–15). `split_rationale` explains why the chosen slices and resource assignments fit that assessment. Validation checks the arithmetic and fields, not whether the evidence warrants the scores.

## Schema example

Illustrative two-child plan: replace the parent, acceptance and evidence with the real source contract before publication. This example passes structural validation; its acceptance is not the acceptance of #1505.

```json
{
  "parent": "ariaxhan/nexus-office#1505",
  "objective": "Document the epic planner and its independent review procedure.",
  "acceptance": ["An operator guide and independent review procedure exist."],
  "complexity": {
    "size": {"score": 1, "evidence": "Two bounded documentation artifacts."},
    "risk": {"score": 1, "evidence": "Publication instructions require review against source."},
    "files": {"score": 1, "evidence": "Two separate Markdown files."},
    "dependencies": {"score": 0, "evidence": "Both documents can be derived directly from runner/epic.py."},
    "unknowns": {"score": 0, "evidence": "CLI and receipt behavior resolved by reading runner/epic.py.", "resolved": true},
    "calculation": 3,
    "split_rationale": "Two independent documentation slices, one bounded documentation executor each."
  },
  "children": [
    {
      "id": "guide",
      "title": "Write planner command guide",
      "repo": "ariaxhan/nexus-office",
      "objective": "Document commands and publication recovery.",
      "acceptance": ["Guide matches runner/epic.py.", "CHECK: python3.12 -m runner epic --help exits 0."],
      "context": {
        "requirements": ["Describe prompt, validate, publish and immutable-plan recovery."],
        "evidence": ["runner/epic.py: main, validate and publish are the primary contract; capture the checkout SHA before handoff."],
        "prior_work": ["runner/sdk_policy.py SPLIT selects the planner publication path."]
      },
      "files": ["docs/epic-planner.md"],
      "constraints": ["Change only the assigned document; do not publish issues."],
      "steps": ["Read runner/epic.py and runner/sdk_policy.py; document exact arguments, schema and recovery; run the acceptance command."],
      "done": ["Return the guide and exact help output."],
      "resources": {"executor": "One bounded documentation agent", "tools": ["Local source reader", "Python 3.12"]},
      "depends_on": [],
      "covers": [1]
    },
    {
      "id": "review",
      "title": "Write independent brief review procedure",
      "repo": "ariaxhan/nexus-office",
      "objective": "Document how to test a brief with a fresh executor.",
      "acceptance": ["Procedure requires execution without additional context.", "CHECK: python3.12 -m runner epic --help exits 0."],
      "context": {
        "requirements": ["Distinguish structural validation from actual execution quality."],
        "evidence": ["runner/epic.py: validate checks fields and dependency structure; capture the checkout SHA before handoff."],
        "prior_work": ["runner/sdk_policy.py SPLIT requires independently executable children."]
      },
      "files": ["docs/epic-brief-review.md"],
      "constraints": ["Change only the assigned document; do not publish issues."],
      "steps": ["Read the planner validation contract; write a procedure that records fresh execution, acceptance output and any clarification needed."],
      "done": ["Return the procedure and exact help output."],
      "resources": {"executor": "One bounded documentation agent", "tools": ["Local source reader", "Python 3.12"]},
      "depends_on": [],
      "covers": [1]
    }
  ]
}
```

## Dependencies and proof

- Add an edge only when execution needs another child's completed output. Name that output and why it is required in `reason`, e.g. `{"id":"schema","reason":"Requires the parser contract produced by schema before implementing its consumer."}`.
- Independent slices use `[]`; do not invent sequencing for convenience. Never depend on the parent. Unknown, duplicate, self and cyclic dependencies fail validation. Publication converts child IDs into `Depends on owner/repo#number: reason` declarations for the existing DAG scheduler.
- Validation checks structure: fields, score sum, acceptance coverage, unique file ownership and acyclic dependencies. It cannot prove requirement completeness, evidence quality, justified edges or zero-interpretation briefs; even `CHECK:` is checked only as a substring.
- A fresh execution proves brief quality: give a fresh agent only a real published child's body, have it execute and pass every acceptance condition, and retain exact verification output. Record any additional context or clarification needed; revise the brief if reconstruction was necessary. A valid plan alone does not satisfy the parent's live-execution acceptance.

## Publication effects and recovery

- Publication uses the canonical issue renderer/publisher. It creates children in prerequisite order, retaining verbatim parent requests/provenance and labeling execution instructions as interpretation. Children carry their specified context, files, constraints, steps, done, resources and dependency reasons.
- After all children exist, the existing parent receives the planned goal, child links, dependencies on every child, complexity evidence and planned acceptance evidence. Original acceptance texts and completion states remain unchanged. Legacy migration retains the entire original body verbatim and requires 1–5 checkbox acceptance conditions; otherwise migrate explicitly first. Keep the parent open for actual child completion.
- Publication is serialized per immutable plan. Receipt location: `${RUNNER_HOME}/epic-plans/<digest>.json`; default `RUNNER_HOME` is `~/Library/Application Support/runner`. Digest is SHA-256 of the plan serialized as sorted-key JSON. The receipt stores the original parent/base body hash, plan, created child references, rendered records and `complete` state; writes are atomic with mode `0600`.
- After interruption or partial failure, retain the unchanged plan and receipt, use the same `RUNNER_HOME`, and rerun:

  ```sh
  python3.12 -m runner epic publish PLAN.json
  ```

- Already recorded children are checked against their live open state, title and rendered body before continuing. A child created just before a crash is recovered through its `runner.epic/v1:<digest>:<child-id>` artifact marker using REST pagination; its contract must match. Receipt progress is saved after each child. A crash after parent publication can resume by recognizing the expected parent body.
- Completed retries verify live parent/child contracts before returning the receipt. Duplicate markers, altered/closed children, mismatched recovered contracts or parent edit conflicts require reconciliation; inspect the receipt and live records before retrying. Do not delete receipts or change the plan to bypass an error: changed content gets a new digest and can create another set of children. Publication is resumable, not transactional; failure does not roll back already created issues.
