# Epic planner operator guide

Owner: [ariaxhan/nexus-office#1505](https://github.com/ariaxhan/nexus-office/issues/1505).
Contract: `runner/epic.py`; host split policy: `runner/sdk_policy.py`.

## Plan, validate, publish

Run from the Nexus Office checkout with Python 3.12. Prompt and publication need
GitHub access and the canonical ancestor-workspace
`.claude/skills/vaults-issue-writing/scripts/issue_record.py`; prompt also resolves
the parent repository's local path. Validation only reads the local JSON file.

```sh
python3.12 -m runner epic --help
python3.12 -m runner epic prompt ariaxhan/nexus-office#1505 > epic-prompt.txt
# Give epic-prompt.txt to the planning agent; save its JSON response as PLAN.json.
python3.12 -m runner epic validate PLAN.json
# Explicit GitHub mutation; run only when the reviewed plan is ready:
python3.12 -m runner epic publish PLAN.json
```

- `prompt REF`: fetches the existing issue; prints planning instructions, schema
  and source issue data. It does not invoke an agent, generate a plan or publish.
- Planner: read repository instructions, primary files, prior issues, PRs and
  commits. Resolve mechanisms and unknowns before handoff. If one session
  suffices, execute the task instead of splitting. Otherwise choose 2–5
  independently shippable slices.
- `validate FILE`: prints `{"valid": true, "order": ["child-id", "..."]}` on
  success. `order` is a topological publication order; independent children need
  no execution ordering. Invalid JSON or contract violations fail the command.
- `publish FILE`: validates, creates children in dependency order, then updates
  the existing parent. Prints JSON containing the publication state and
  `receipt` path. There is no separate resume command or dry-run flag.

## Plan fields

Objects require exactly the keys below. Text must be meaningful and nonempty;
standalone `TBD`, `TODO`, `unknown` and `n/a` placeholders are rejected.
Text arrays are nonempty; `depends_on` may be empty.

| Field | Contract |
| --- | --- |
| `parent` | Existing `owner/repo#number`, positive issue number. |
| `objective` | Overall objective; preserve original intent. Publisher writes this into the parent's goal. |
| `acceptance` | 1–5 strings, exactly the original parent acceptance texts in their original order. Publication checks equality; local validation cannot. |
| `complexity` | Five dimensions below, plus integer `calculation` and text `split_rationale`. |
| `children` | 2–5 child objects; complete schema below. |

Each child requires:

| Field | Contract |
| --- | --- |
| `id` | Unique identifier matching `[a-z][a-z0-9_-]*`. |
| `title`, `objective` | Concrete title and exact bounded outcome. |
| `repo` | `owner/repo`; same repository as parent, case-insensitive comparison. Cross-repository slices unsupported in v1. |
| `acceptance` | 1–5 strings; at least one contains `CHECK:` followed by the exact verification command or URL and expected result. Validator checks the marker, not command correctness. |
| `context` | Exactly `requirements`, `evidence`, `prior_work`: nonempty text arrays. Include exact requirements, pinned source/file/commit evidence and relevant prior decisions. State an evidenced absence explicitly when applicable. |
| `files` | Nonempty array of exact normalized relative file paths. No absolute paths, `..`, globs, backslashes or `.`. No duplicate ownership, including within one child. |
| `constraints` | Nonempty text array of boundaries and prohibited changes. |
| `steps` | Nonempty text array: chosen implementation, commands and expected results; no design decisions left to executor. |
| `done` | Nonempty text array defining completion and required evidence. |
| `resources` | Exactly `executor` (meaningful text) and `tools` (nonempty text array). Specify the bounded executor and required capabilities. |
| `depends_on` | Array of objects with exactly `id` and meaningful `reason`; IDs refer to other children. Empty means parallel. |
| `covers` | Nonempty array of 1-based integer indices into parent `acceptance`; collectively children must cover every parent condition. |

Exact ownership is a write boundary. Put read-only context paths in evidence;
assign each changed file to one child. Resolve shared-file work in planning.
Every child must execute from its own issue body: objective, acceptance, context,
files, constraints, steps, resources and definition of done. A smaller model
must not reconstruct reality, coordinate siblings or choose the mechanism.

Declare a dependency only when the child needs a specific completed output of
another child. Name that output and explain why execution requires it. Reject
cycles, self-edges, unknown IDs and repeated edges. Independent children use
`[]`; never make a child depend on its parent. Publication translates child IDs
into `Depends on owner/repo#number: reason` for the existing DAG scheduler.

## Estimated complexity

The implemented rubric is **0 none, 1 low, 2 moderate, 3 high**, independently
for `size`, `risk`, `files`, `dependencies`, `unknowns`. Each dimension is
`{"score": integer, "evidence": "concrete supporting evidence"}`;
`unknowns` additionally requires `"resolved": true` and resolution evidence.

- `size`: scope and amount of implementation work.
- `risk`: failure impact and verification difficulty.
- `files`: breadth of changed file ownership.
- `dependencies`: genuine prerequisite relationships.
- `unknowns`: uncertainty investigated; record resolved findings before handoff.
- `calculation`: integer sum of all five scores, 0–15.
- `split_rationale`: why these slices and resources fit the estimate.

These are estimates, not measured cost or duration. There are no implemented
numeric thresholds mapping score to child count. Do not invent automatic split
rules or hand unresolved investigation to an execution child.

Example complexity object (illustrative interpretation, not measured evidence):

```json
{
  "size": {"score": 2, "evidence": "Two independently shippable documentation sections."},
  "risk": {"score": 1, "evidence": "Documentation only; command examples checked against parser."},
  "files": {"score": 1, "evidence": "Two files, each assigned to one child."},
  "dependencies": {"score": 0, "evidence": "Both guides consume the existing CLI independently."},
  "unknowns": {"score": 0, "evidence": "Parser and publication recovery inspected; no unresolved choices.", "resolved": true},
  "calculation": 4,
  "split_rationale": "Two separate guides with disjoint files and no prerequisite edges."
}
```

Dependency fragment when a real prerequisite exists:

```json
{"depends_on": [{"id": "schema", "reason": "Requires the finalized schema fixture produced by schema to generate the compatibility reference."}]}
```

Fragments are not complete publishable plans. Use the full schema emitted by
`prompt` and replace illustrative claims with primary evidence.

## Publication effects and recovery

- Preserve exact original requests and provenance; label planning decisions as
  implementation interpretation. Children inherit the parent's original
  requests. Parent acceptance texts **and completion states remain unchanged**;
  do not replace them with child acceptance or mark them done after planning.
- Parent goal becomes `objective`; publication adds child links to artifacts,
  parent dependencies on every child, complexity evidence and planned acceptance
  evidence. The parent remains open while the DAG waits for child completion.
- Legacy parents without a canonical record retain their entire original body
  verbatim as a request. Migration requires 1–5 checkbox acceptance conditions;
  migrate explicitly first if the legacy body cannot meet that rule.
- Publication is serialized per immutable plan. Receipt location:
  `$RUNNER_HOME/epic-plans/<digest>.json`, defaulting to
  `~/Library/Application Support/runner/epic-plans/<digest>.json`.
  Digest is SHA-256 of the parsed plan serialized with sorted keys.
- Receipt stores the plan, original parent snapshot/base, created child refs,
  expected records and `complete`. It is atomically saved after each child and
  after the parent update. Child artifacts carry
  `runner.epic/v1:<digest>:<child-id>` recovery markers.

After interruption or partial publication:

```sh
python3.12 -m runner epic publish PLAN.json
```

Use the same unchanged plan and `RUNNER_HOME`; retain the receipt. Recorded
children are checked against live open issues and skipped. If creation succeeded
before receipt persistence, REST pagination finds the marker and recovers the
matching child instead of creating another. The remaining children and parent
update then continue. A complete receipt is rechecked against live contracts
before being returned.

A changed plan produces a different digest and publication identity, not a
resume. Do not delete receipts or edit the plan to bypass failures. Duplicate
markers, changed/reclosed children, recovered contracts differing from the plan,
or completed-publication drift require inspecting and reconciling live issues
with the receipt before retry. Parent publication uses its captured base for
conflict protection; reconcile concurrent parent edits rather than overwriting
original acceptance or provenance. There is no automatic rollback of children
already created.

## What verification proves

Validation checks structure: required fields, bounds, score sum, ownership,
coverage and an acyclic dependency graph. It does not prove evidence accuracy,
executable commands, sufficient context, useful resource choices or brief quality.

Original parent acceptance remains authoritative, including the live proof:
split a real complex issue, then give a fresh agent only one published child body.
The agent must execute without additional context or interpretation and pass
that child's acceptance. Record its execution and acceptance evidence against
the parent. A valid JSON plan or successful publication alone does not satisfy
that requirement.
