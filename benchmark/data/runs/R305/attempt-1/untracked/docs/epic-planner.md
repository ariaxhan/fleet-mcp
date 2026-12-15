# Epic planner operator guide

Owner: ariaxhan/nexus-office#1505 (Nexus Office chat).
Contract: [runner/epic.py](../runner/epic.py); host split policy:
[runner/sdk_policy.py](../runner/sdk_policy.py), `SPLIT`.

Implementation interpretation: this guide describes the pinned host implementation.
Original requests remain authoritative in the parent issue; planning resolves execution
choices without replacing those requests or weakening acceptance.

## Commands

Run from the repository root with Python 3.12:

```sh
python3.12 -m runner epic --help
python3.12 -m runner epic prompt ariaxhan/nexus-office#1505 > epic-prompt.txt
```

`prompt` fetches the existing issue and prints planning instructions, the exact schema,
the repository path and source issue data. It does not generate a plan or mutate issues.
Read repository instructions, primary files, pinned evidence, prior issues, PRs and
commits; resolve design choices and unknowns. Give the prompt to the planning agent,
then save its reviewed JSON output as `PLAN.json` (no Markdown fences).
If one session suffices, host policy says to execute the task instead of splitting.
Otherwise choose 2–5 independently shippable slices.

```sh
python3.12 -m runner epic validate PLAN.json
```

Validation is local and read-only. Success prints
`{"valid": true, "order": ["child_id", "other_id"]}` with a topological order.
Fix reported errors and rerun. Validation checks structure; it does not establish
that evidence is true, commands pass, dependencies are necessary or briefs are sufficient.
A fresh agent executing a child from its body alone and passing acceptance proves brief
quality. Preserve #1505's live-execution acceptance until that execution is evidenced.

After reviewing the plan and authorizing GitHub writes:

```sh
python3.12 -m runner epic publish PLAN.json
```

There are no publish/dry-run/resume flags. `publish` validates again and prints JSON
containing the plan, digest, parent snapshot, child ID-to-reference mapping, records,
`complete` and `receipt`. The module entry point `python3.12 -m runner.epic` also
accepts these same subcommands; the generated prompt uses that spelling.

Host prerequisites for `prompt`/`publish`: the canonical
`.claude/skills/vaults-issue-writing/scripts/issue_record.py` must be discoverable
above the module, with its GitHub access available. `prompt` also resolves the
repository through `runner.agent.repo_path`. Local validation needs neither GitHub
nor the canonical publisher.

## Plan fields

All fields below are required; objects reject extra keys. Text must be nonblank,
not a bare `tbd`, `todo`, `unknown` or `n/a`. Text arrays are nonempty.

| Top-level field | Contract |
| --- | --- |
| `parent` | Existing `owner/repo#number`; positive issue number. |
| `objective` | Overall objective; preserve original intent. |
| `acceptance` | 1–5 strings, exactly the parent's acceptance texts in their original order. Publication checks equality. |
| `complexity` | Five scored dimensions, `calculation`, `split_rationale`; below. |
| `children` | 2–5 child objects; below. |

| Child field | Contract |
| --- | --- |
| `id` | Unique identifier matching `[a-z][a-z0-9_-]*`. |
| `title`, `objective` | Concrete issue title and exact result owned by this slice. |
| `repo` | `owner/repo`, same repository as parent (case-insensitive comparison); v1 forbids cross-repository children. |
| `acceptance` | 1–5 strings; at least one contains `CHECK:` followed by the exact verification command or URL. Include expected results. |
| `context` | Exactly `requirements`, `evidence`, `prior_work`, each a nonempty text array. Supply requirements, pinned primary evidence and relevant prior work, sufficient without chat history. |
| `files` | Nonempty array of exact normalized relative file paths. No absolute paths, `..`, backslashes or glob characters `*?[`. No file may appear twice, even within one child. |
| `constraints` | Nonempty text array of boundaries and prohibited scope. |
| `steps` | Nonempty text array: chosen mechanism, ordered implementation instructions and commands. Resolve choices before handoff. |
| `done` | Nonempty text array defining the finished result and required evidence. |
| `resources` | Exactly `executor` (meaningful text) and `tools` (nonempty text array); specify the bounded executor and tools required. |
| `depends_on` | Array of objects containing exactly `id` and `reason`; `[]` means parallel. |
| `covers` | Nonempty array of 1-based parent acceptance indices. Every parent condition must be covered by at least one child. |

Ownership is by `(repo, exact path)`. A prerequisite edge does not permit shared file
ownership. Resolve shared edits into one owning slice before publication. Context
must carry all evidence a smaller executor needs, including exact requirements,
chosen behavior, commands, expected results and definition of done.

Child-field example (fragment, not a complete plan):

```json
{
  "id": "guide",
  "title": "Document the epic planner",
  "repo": "ariaxhan/nexus-office",
  "objective": "Callers can plan, validate, publish and resume an epic.",
  "acceptance": ["Document publication effects and recovery.", "CHECK: python3.12 -m runner epic --help exits 0."],
  "context": {
    "requirements": ["Preserve original parent acceptance and requests."],
    "evidence": ["Read runner/epic.py at the assigned source revision."],
    "prior_work": ["runner/sdk_policy.py SPLIT defines the host split workflow."]
  },
  "files": ["docs/epic-planner.md"],
  "constraints": ["Change only the assigned documentation file."],
  "steps": ["Read runner/epic.py; document its fields, commands and recovery; run the acceptance command."],
  "done": ["Guide matches the implemented public contract; return exact verification output."],
  "resources": {"executor": "One bounded documentation agent", "tools": ["Local source reader", "Python 3.12"]},
  "depends_on": [],
  "covers": [1]
}
```

## Estimated complexity and dependencies

Each dimension is an object with integer `score` and concrete `evidence` text:

| Dimension | Evidence to inspect |
| --- | --- |
| `size` | Amount of implementation and verification work. |
| `risk` | Failure impact and safeguards. |
| `files` | Exact file scope and ownership boundaries. |
| `dependencies` | Genuine prerequisite outputs and sequencing. |
| `unknowns` | Questions discovered, chosen answers and evidence resolving them. |

The implemented rubric is **0 none, 1 low, 2 moderate, 3 high** for every dimension.
These are estimates, not measurements. No numeric thresholds automatically determine
the number of slices. `calculation` is the integer sum of the five scores (0–15);
`split_rationale` explains why the proposed boundaries and resources fit that estimate.
`unknowns` additionally requires `"resolved": true`; its evidence must explain the
resolutions, not merely assert readiness.

Example complexity object:

```json
{
  "size": {"score": 2, "evidence": "Planner, tests and operator guide are separate deliverables."},
  "risk": {"score": 2, "evidence": "Publication writes issues; retry behavior needs verification."},
  "files": {"score": 1, "evidence": "Three exact paths with separate owners."},
  "dependencies": {"score": 1, "evidence": "Guide requires the implemented CLI contract."},
  "unknowns": {"score": 1, "evidence": "Resolved recovery semantics by reading publish() and its tests.", "resolved": true},
  "calculation": 7,
  "split_rationale": "Three bounded owners: implementation, verification and guide; guide follows the contract."
}
```

Declare an edge only when a child needs a specific output completed first, e.g.
`"depends_on": [{"id": "planner", "reason": "Needs the implemented CLI schema to document exact commands."}]`.
Independent children use `[]` and can run in parallel under the existing DAG.
Validation rejects unknown IDs, duplicate edges, self-dependencies and cycles.
Children never depend on their parent. Publication translates child IDs into
`Depends on owner/repo#number: reason` entries.

## Publication effects and recovery

- Publication updates the existing parent; it does not create a replacement epic.
  It creates children in prerequisite order through the canonical issue publisher.
- Children receive owner `Nexus Office chat`, their own acceptance (initially unchecked),
  execution details labeled Interpretation, dependency reasons, evidence and a stable
  `runner.epic/v1:<digest>:<child-id>` artifact marker. Original parent requests are
  copied verbatim into every child.
- After all children exist, the parent gains child links, dependencies on every child,
  complexity evidence and planned acceptance evidence. Its goal becomes `objective`;
  its approach describes the epic. Original acceptance text and completion states,
  requests and provenance remain unchanged. For a legacy parent, the entire original
  body is retained verbatim; migration requires 1–5 acceptance checkboxes.
- Publication does not execute children or close the parent. Host split completion
  returns all published child URLs and leaves the parent open; the DAG waits for
  actual child completion.
- Receipts live at `$RUNNER_HOME/epic-plans/<digest>.json`; default `RUNNER_HOME` is
  `~/Library/Application Support/runner`. The digest is SHA-256 of the sorted-key
  JSON plan. A per-digest `.lock` serializes publication; receipt writes are atomic
  and mode `0600`. Keep the receipt and the exact plan.

After interruption, rerun the same command with the same unchanged plan and the same
`RUNNER_HOME`:

```sh
python3.12 -m runner epic publish PLAN.json
```

The publisher loads the receipt, verifies previously recorded children, skips them,
then resumes missing children and the parent update. If creation succeeded before
receipt saving, REST pagination finds the stable artifact marker and checks the
recovered contract before reuse. Partial publication is not rolled back.

Do not edit the plan to retry: content changes select a different digest and can
create another publication. Do not delete receipts or manually duplicate children.
Duplicate markers, changed/closed recorded children, mismatched recovered contracts
or a conflicting parent edit require reconciliation against the saved plan and
live records before retry. The canonical parent publisher uses the saved base to
guard the update. A completed retry verifies exact live parent/child contracts and
open children; drift causes refusal rather than silent repair. There is no force
flag. Restore or deliberately reconcile the affected contracts through the normal
owner workflow, retaining original requests and acceptance.
