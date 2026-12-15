# Epic planner operator guide

Owner: ariaxhan/nexus-office#1505 (Nexus Office chat).
Contract: [runner/epic.py](../runner/epic.py); host policy:
[runner/sdk_policy.py](../runner/sdk_policy.py), `SPLIT`.

## Original request and implementation interpretation

Original request: estimate a complex task, split it into an epic with fully
specified subissues, and allocate resources before execution. A smaller model
must execute each brief with zero interpretation: no reconstructing context,
coordinating, or deciding outside its slice. Use DAG prerequisites only where
order matters; independent work remains parallel. Preserve the parent's original
requests and acceptance. The original live acceptance includes a real split and
a fresh agent completing a subissue with no additional context.

Implementation interpretation: the caller researches and writes a JSON plan;
`prompt` supplies the planning contract, not an automatically generated plan.
`validate` checks structure; **a fresh execution proves brief quality**. Passing
validation does not establish factual evidence, sensible scores, executable
commands, or sufficient context. Publication alone does not satisfy the original
live execution acceptance. If one session suffices, host policy says to execute
the task rather than split it.

## Commands

Run from the repository root with Python 3.12. `prompt` and `publish` require
the canonical workspace `issue_record.py`, repository resolution and authorized
GitHub access. `validate` is local and credential-free.

```sh
python3.12 -m runner epic --help
python3.12 -m runner epic prompt ariaxhan/nexus-office#1505 > epic-prompt.txt
python3.12 -m runner epic validate PLAN.json
python3.12 -m runner epic publish PLAN.json
```

- `prompt REF`: fetches the existing parent; prints research instructions, exact
  schema and source issue as data. No remote writes. Read repository instructions,
  primary files, pinned evidence, prior issues/PRs/commits; resolve design choices
  and unknowns. Write the resulting plan to `PLAN.json`, not the prompt text.
- `validate FILE`: parses JSON; prints `{"valid": true, "order": [...]}` on
  success. Order is topological, not an instruction to serialize independent
  execution. Invalid plans fail with an error and nonzero exit.
- `publish FILE`: validates, creates/reuses children, updates the existing parent,
  and prints JSON state including `digest`, `children` (id → issue reference),
  `complete` and `receipt`. This command performs remote writes; run only when
  publication is authorized. There is no dry-run, resume flag or output-file flag.

The direct module form `python3.12 -m runner.epic validate PLAN.json` in the
generated prompt is also supported. The three commands accept only their single
positional argument; `--help` displays usage.

## Plan fields

Objects require exactly the keys below: extra keys are rejected. Strings must
be meaningful and nonblank; bare `TBD`, `TODO`, `unknown` and `n/a` are rejected.
Text arrays are nonempty; only `depends_on` may be empty.

| Root field | Contract |
| --- | --- |
| `parent` | Existing `owner/repo#number`, positive issue number. |
| `objective` | Overall objective; becomes the parent's goal. Preserve original intent. |
| `acceptance` | 1–5 strings, exactly the original parent's acceptance texts in order. Publication checks equality; validation cannot compare to the live parent. |
| `complexity` | Five estimated dimensions, `calculation`, `split_rationale`; see below. |
| `children` | 2–5 independently shippable, fully specified slices. |

| Child field | Contract |
| --- | --- |
| `id` | Unique identifier matching `[a-z][a-z0-9_-]*`. |
| `title`, `objective` | Specific title and exact outcome. |
| `repo` | `owner/repo`; same repository as parent, case-insensitive. |
| `acceptance` | 1–5 strings; at least one contains `CHECK:` plus the exact verification command or URL and expected result. Validator checks the marker, not command correctness. |
| `context` | Exactly `requirements`, `evidence`, `prior_work`: nonempty string arrays. Supply requirements, pinned primary evidence and relevant prior work, including explicit absence when applicable. |
| `files` | Nonempty array of exact normalized relative file paths; exclusive ownership. No absolute paths, `..`, globs, backslashes or `.`. No file may appear twice across children, including twice in one child. |
| `constraints` | Nonempty string array of boundaries and non-goals. |
| `steps` | Nonempty string array: chosen mechanism, implementation steps, commands and expected results. Resolve choices before handoff. |
| `done` | Nonempty string array defining completion and required evidence. |
| `resources` | Exactly `executor` (meaningful string) and `tools` (nonempty string array); name the bounded executor and required capabilities/tools. |
| `depends_on` | Array of `{ "id": "child-id", "reason": "concrete prerequisite" }`; `[]` means parallel. |
| `covers` | Nonempty array of 1-based parent acceptance indices; every parent condition must be covered by at least one child. |

Exact ownership means naming each writable file, including tests and documentation.
Reference-only evidence belongs in `context.evidence`. Resolve shared-file edits
into one owner before publishing; adding a dependency does not permit duplicate
file ownership.

Example child fragment (illustrative, not a complete publishable plan):

```json
{
  "id": "guide",
  "title": "Document the epic planner",
  "repo": "ariaxhan/nexus-office",
  "objective": "Let operators plan, validate, publish and resume an epic",
  "acceptance": [
    "Guide documents the implemented schema and recovery workflow",
    "CHECK: python3.12 -m runner epic --help exits 0; all documented planner commands match runner/epic.py"
  ],
  "context": {
    "requirements": ["Preserve original parent acceptance and requests"],
    "evidence": ["runner/epic.py at the assigned checkout revision: CLI, validate and publish"],
    "prior_work": ["DAG landed as 5d2ed2e; existing dependency scheduling is unchanged"]
  },
  "files": ["docs/epic-planner.md"],
  "constraints": ["Edit only the assigned file; do not publish issues"],
  "steps": ["Read runner/epic.py and runner/sdk_policy.py; document exact commands and recovery; run the acceptance command"],
  "done": ["Guide matches source; return the file and exact verification output"],
  "resources": {"executor": "One bounded documentation agent", "tools": ["Local source reads", "Python 3.12"]},
  "depends_on": [],
  "covers": [1]
}
```

For a real brief, replace revision descriptions with pinned evidence and include
every decision needed to execute that specific slice.

## Estimated complexity and dependencies

Score each dimension using the implemented rubric: **0 none, 1 low, 2 moderate,
3 high**. These are estimates, not measurements or model-routing thresholds.

| Dimension | Evidence to supply |
| --- | --- |
| `size` | Work scope and bounded outcomes. |
| `risk` | Failure impact, compatibility and verification burden. |
| `files` | Exact file scope and ownership boundaries. |
| `dependencies` | Actual prerequisite artifacts/interfaces. |
| `unknowns` | Investigated uncertainty, chosen resolutions and supporting evidence. |

Each dimension is `{ "score": 0, "evidence": "concrete supporting evidence" }`;
`unknowns` additionally requires `"resolved": true`. Scores and `calculation`
must be integers, not booleans. `calculation` is the five-score sum (0–15).
`split_rationale` explains why the proposed 2–5 slices fit the estimate and their
ownership boundaries. No automatic score-to-child-count mapping exists.

Declare an edge only when a child requires another child's completed artifact.
Name that artifact and why it blocks execution in `reason`. Convenience, similar
topics and a preferred work order do not justify edges. Use child ids, never
the parent reference; unknown, self, duplicate and cyclic edges are rejected.
Publication renders edges as `Depends on owner/repo#N: reason`. The parent waits
on every child; independent children remain eligible for parallel DAG execution.

## Publication effects and recovery

- Publication uses the canonical issue renderer/publisher. It pre-renders parent
  and child contracts before creating issues, then creates children in dependency
  order. Each child carries the original parent requests, explicit interpretation,
  evidence, acceptance, resources and justified dependencies.
- The existing parent gains all child links, child dependencies and complexity
  evidence. Its goal becomes `objective`; original acceptance texts **and done
  flags**, requests and provenance remain authoritative and unchanged. Legacy
  migration retains the entire original body verbatim; a legacy parent needs
  1–5 checkbox acceptance conditions or explicit migration first.
- Leave the parent open. Publication does not execute children or prove acceptance.
  After publication, host split policy returns the parent URL and every child URL
  in `children`, with `done=true`, empty `commit` and empty `evidence`; the DAG
  waits for actual child completion.
- Receipt location: `$RUNNER_HOME/epic-plans/<digest>.json`; default home is
  `~/Library/Application Support/runner`. Digest is SHA-256 of
  `json.dumps(plan, sort_keys=True).encode()`. A per-digest lock serializes writes;
  receipts are atomically saved after progress and include the immutable plan,
  original parent snapshot, child references and published records.

After interruption, retain the same JSON plan and runner home, inspect the receipt,
then rerun the **same** command:

```sh
python3.12 -m runner epic publish PLAN.json
```

Recorded children are checked against their exact live contracts before continuing.
A child created before its receipt was saved is recovered through the unique
`runner.epic/v1:<digest>:<child-id>` marker using paginated REST reads, avoiding
eventually consistent search. Remaining children are created, the parent is
updated last, and `complete` becomes true. A completed retry verifies live parent
and child contracts instead of creating another set; children must still be open.

Duplicate markers, changed/closed children, mismatched recovered contracts or
parent concurrency conflicts require reconciliation with the saved contracts
before retrying. Do not delete receipts, switch runner homes or edit the plan to
force a retry: changed plan content produces a different digest and may create
another set of issues. There is no automatic rollback or reconciliation command.
