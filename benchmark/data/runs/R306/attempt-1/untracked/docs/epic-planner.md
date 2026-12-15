# Epic planner operator guide

Owner: ariaxhan/nexus-office#1505 (Nexus Office chat).

Implementation interpretation: this guide describes `runner/epic.py`, dispatched by
`runner/__main__.py`, and the split policy in `runner/sdk_policy.py`. The canonical
checkout has additional publication internals; the commands and plan schema below
match this checkout. Original requests remain authoritative; planning does not
replace them.

## Plan, validate, publish

Run from the repository root with Python 3.12:

```sh
python3.12 -m runner epic --help
python3.12 -m runner epic prompt ariaxhan/nexus-office#1505 > /tmp/epic-prompt.txt
python3.12 -m runner epic validate /tmp/PLAN.json
python3.12 -m runner epic publish /tmp/PLAN.json
```

- `prompt REF`: fetches the existing issue and prints a planning prompt containing
  its source data and exact schema. Read-only on GitHub; does not generate a plan
  file or invoke an agent. Requires canonical `vaults-issue-writing`'s
  `.claude/skills/vaults-issue-writing/scripts/issue_record.py` discoverable above
  the planner, authenticated GitHub access, and repository path resolution.
- Give that prompt to the planning agent. Inspect repository instructions, primary
  files, prior issues, PRs and commits; resolve design choices before handoff.
  Save only the resulting JSON as `/tmp/PLAN.json`. If one session suffices,
  execute the task instead of splitting it.
- `validate FILE`: local structural checks; prints
  `{"valid": true, "order": ["first", "second"]}` for the example below.
  No GitHub publication. Errors fail the command.
- Review the briefs and intended GitHub mutations, then explicitly run
  `publish FILE`. There are no dry-run, force, resume, output or model flags.
  `python3.12 -m runner.epic` accepts the same subcommands; the generated prompt
  uses that module spelling for validation.

Validation checks structure; a fresh execution proves brief quality. A passing
validator cannot establish that evidence is accurate, a dependency is necessary,
commands pass, or a smaller model can execute without interpretation. For the
parent's live acceptance, give a fresh agent only a published child's body;
record its execution and passing acceptance without supplementary context.
Publishing alone does not satisfy that acceptance.

## Plan contract

Objects accept exactly the fields listed here; extra fields fail validation.
Text must be meaningful and nonblank (not `TBD`, `TODO`, `unknown` or `n/a`).
Arrays of text must be nonempty.

| Field | Contract |
| --- | --- |
| `parent` | Existing `owner/repo#number`; publication updates it, rather than creating another parent. |
| `objective` | Overall objective, consistent with original scope; becomes the parent goal. |
| `acceptance` | 1–5 strings, exactly the original parent acceptance texts in order. Publication checks equality; local validation does not fetch the parent. |
| `complexity` | Five scored dimensions plus integer `calculation` and meaningful `split_rationale`; see rubric. |
| `children` | 2–5 independently shippable, fully specified slices. |

Each child requires:

| Field | Contract |
| --- | --- |
| `id` | Unique identifier matching `[a-z][a-z0-9_-]*`. |
| `title`, `objective` | Concrete issue title and exact bounded outcome. |
| `repo` | `owner/repo`, same as the parent repository (case-insensitive comparison); v1 rejects cross-repository children. |
| `acceptance` | 1–5 conditions; at least one contains `CHECK:` with the exact verification command or URL. State expected results. |
| `context` | Exactly `requirements`, `evidence`, `prior_work`: nonempty text arrays. Include exact requirements, pinned sources, relevant files and prior decisions. Explicitly describe absence when no prior work exists. |
| `files` | Nonempty array of exact normalized relative paths. No absolute paths, `..`, globs, backslashes or shared file ownership, even between dependent children. |
| `constraints` | Nonempty array of boundaries and excluded work. |
| `steps` | Nonempty array of chosen implementation steps, commands and expected behavior; no unresolved design decisions. |
| `done` | Nonempty array defining completion and required evidence. |
| `resources` | Exactly `executor` (text) and `tools` (nonempty text array); name suitable execution resources explicitly. |
| `depends_on` | Array of `{ "id": "child-id", "reason": "concrete prerequisite" }`; empty means independent. |
| `covers` | Nonempty array of 1-based parent acceptance indices. Collectively cover every parent condition. |

Every brief must stand alone: objective, acceptance, all context and files,
constraints, implementation mechanism and definition of done. Child issue owner
is `Nexus Office chat`; `resources.executor` describes execution resources.

### Estimated complexity rubric

Scores are estimates, not measurements or an automatic child-count formula.
The implemented scale is **0 none, 1 low, 2 moderate, 3 high**, for each dimension:

| Dimension | Evidence to supply |
| --- | --- |
| `size` | Work volume and independently deliverable outcomes. |
| `risk` | Failure modes, affected behavior and verification needs. |
| `files` | Exact scope and ownership boundaries. |
| `dependencies` | Actual prerequisite contracts or artifacts. |
| `unknowns` | Investigated uncertainties, chosen resolutions and supporting evidence. |

Each dimension is `{ "score": 0, "evidence": "concrete evidence" }`;
`unknowns` additionally requires `"resolved": true`. Integer scores only.
`calculation` is the sum (0–15); `split_rationale` explains why the proposed
2–5 slices fit that estimate. No numeric thresholds select the split. Resolve
unknowns in evidence before handing off; setting the flag alone proves nothing.

### Ownership and dependency decisions

- Assign every edited file to exactly one child; name paths, not directories or
  patterns. Reading another child's files does not grant edit ownership.
- Declare an edge only when execution requires another child's completed output.
  Name that output and why it is needed in `reason`.
- Related subject matter or preferred scheduling is insufficient. Independent
  children use `[]` and remain eligible for parallel execution.
- Dependencies reference child IDs, never the parent. Unknown, duplicate, self
  and cyclic edges fail validation. Publishing resolves IDs to issue references
  with reasons and creates issues in topological order; creation itself is serial.
- The parent receives dependencies on every child. Existing DAG scheduling waits
  for actual completion; the planner does not change dependency scheduling.

### Example JSON

Illustrative two-file documentation task; replace its requirements and acceptance
with the real source contract. It is structurally valid, not ready to publish to
#1505: its acceptance intentionally describes a different example task.

```json
{
  "parent": "ariaxhan/nexus-office#1505",
  "objective": "Document the two existing operator workflows",
  "acceptance": ["Both workflow guides contain executable verification commands"],
  "complexity": {
    "size": {"score": 1, "evidence": "Two bounded documentation edits"},
    "risk": {"score": 1, "evidence": "Commands must match the existing CLI"},
    "files": {"score": 1, "evidence": "Two disjoint Markdown files"},
    "dependencies": {"score": 0, "evidence": "Both describe existing commands independently"},
    "unknowns": {"score": 0, "evidence": "CLI flags resolved from runner/epic.py", "resolved": true},
    "calculation": 3,
    "split_rationale": "Separate guides have disjoint ownership and independent checks"
  },
  "children": [
    {
      "id": "first",
      "title": "Document prompt generation",
      "repo": "ariaxhan/nexus-office",
      "objective": "Explain how to obtain the existing planning prompt",
      "acceptance": ["CHECK: python3.12 -m runner epic prompt --help exits 0; guide matches its positional ref argument"],
      "context": {
        "requirements": ["Describe prompt generation and its read-only GitHub behavior"],
        "evidence": ["runner/epic.py: prompt() and main(); inspect before writing"],
        "prior_work": ["Existing prompt subcommand is implemented; no CLI changes required"]
      },
      "files": ["docs/epic-prompt-example.md"],
      "constraints": ["Edit only the owned guide; do not publish issues"],
      "steps": ["Read prompt() and main(); document the ref argument and redirected prompt output"],
      "done": ["Owned guide exists and its acceptance check passes"],
      "resources": {"executor": "One bounded documentation agent", "tools": ["Local source reader", "Python 3.12"]},
      "depends_on": [],
      "covers": [1]
    },
    {
      "id": "second",
      "title": "Document local plan validation",
      "repo": "ariaxhan/nexus-office",
      "objective": "Explain the existing structural validation command",
      "acceptance": ["CHECK: python3.12 -m runner epic validate --help exits 0; guide matches its positional file argument"],
      "context": {
        "requirements": ["Explain that local validation does not prove execution quality"],
        "evidence": ["runner/epic.py: validate() and main(); inspect before writing"],
        "prior_work": ["Existing validate subcommand is implemented; no CLI changes required"]
      },
      "files": ["docs/epic-validate-example.md"],
      "constraints": ["Edit only the owned guide; do not publish issues"],
      "steps": ["Read validate() and main(); document the file argument and valid/order JSON output"],
      "done": ["Owned guide exists and its acceptance check passes"],
      "resources": {"executor": "One bounded documentation agent", "tools": ["Local source reader", "Python 3.12"]},
      "depends_on": [],
      "covers": [1]
    }
  ]
}
```

For a real prerequisite, the consumer could use
`"depends_on": [{"id": "first", "reason": "Requires the exact API contract delivered by first"}]`;
only use this when that contract is actually required. Pin evidence to real source
revisions and locators before handoff; illustrative local references are not a
substitute for that research.

## Publication effects and recovery

- Publication validates the plan, loads the canonical issue renderer/publisher,
  and creates a receipt under
  `${RUNNER_HOME:-$HOME/Library/Application Support/runner}/epic-plans/<digest>.json`.
  The digest is SHA-256 of the sorted-key JSON plan serialization. A per-digest
  lock serializes publication; receipts are atomically replaced with mode `0600`.
- The first receipt captures the original parent record and body hash. Original
  acceptance texts must match exactly. Canonical requests are copied verbatim to
  children; a legacy parent retains its entire original body as a request with
  relayed provenance. Legacy migration requires 1–5 checkbox acceptance entries;
  otherwise migrate explicitly before planning.
- Publisher pre-renders parent and children before issue creation. It creates
  children through canonical `issue_record.py`, retaining requirements and
  chosen implementation under Interpretation, with artifact markers
  `runner.epic/v1:<digest>:<child-id>`. These are issue-body links/dependencies,
  not a separate GitHub subissue API operation.
- After children exist, publisher updates the parent goal, epic description,
  child links, dependencies and complexity evidence. Original acceptance texts,
  checkbox states and request provenance remain authoritative and unchanged.
  Choose `objective` to preserve the original objective's meaning. Publication
  neither executes children nor closes the parent.
- Success prints JSON including `children` (ID → issue reference), stored
  records, `complete: true` and `receipt`. Retain the immutable plan and receipt.

After interruption or a partial failure, keep the same plan contents, receipt
and `RUNNER_HOME`; rerun the identical command:

```sh
python3.12 -m runner epic publish /tmp/PLAN.json
```

- Recorded children are checked against live open issues and skipped. A create
  that succeeded remotely before its receipt was saved is recovered by exact
  artifact marker through paginated REST issue listings, then contract comparison.
- Missing children are created; the parent update completes afterward. If the
  parent already matches its intended rendered record, that write is skipped.
- A completed retry verifies the live parent and child contracts before returning
  the receipt; it does not blindly trust `complete`.
- Duplicate markers, changed/closed children, recovered contract differences,
  completed publication drift or parent update conflicts require inspection and
  reconciliation of live issues against the saved contracts. There is no force
  flag or rollback command; partial issues remain after failure.
- Do not delete receipts, change the plan to retry, or switch `RUNNER_HOME` to
  bypass a failure: another digest/state location can create another set of
  children. JSON whitespace and object-key order do not change the digest;
  changed values or array order do. Correct the underlying conflict before
  resuming the original publication.

The original parent acceptance, including live fresh-agent execution, stays open
until proved. Structural validation and successful publication are intermediate
evidence, not replacement acceptance.
