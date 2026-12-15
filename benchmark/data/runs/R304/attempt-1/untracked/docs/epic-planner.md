# Epic planner operator guide

- Owner: ariaxhan/nexus-office#1505; operational owner: Nexus Office chat.
- Implementation interpretation: this guide describes `runner/epic.py` and the host split policy in `runner/sdk_policy.py`. Original requests remain authoritative; planning adds executable detail, not new scope.
- Purpose: frontload research, design and coordination so a smaller model can execute each subissue from its body alone, with zero interpretation.

## Commands

Run from the nexus-office checkout with Python 3.12 and the runner dependencies installed. `prompt` and `publish` need the canonical workspace's `.claude/skills/vaults-issue-writing/scripts/issue_record.py`, repository resolution and authenticated GitHub access. `validate` checks local JSON without those GitHub operations.

```sh
python3.12 -m runner epic --help
python3.12 -m runner epic prompt ariaxhan/nexus-office#1505 > epic-prompt.txt
python3.12 -m runner epic validate PLAN.json
python3.12 -m runner epic publish PLAN.json
```

- `prompt REF`: reads the existing issue; prints planning instructions, exact schema and source issue data. Does not generate a plan or publish issues. Give this output to the planning agent; save its researched JSON as `PLAN.json`.
- `validate FILE`: parses JSON; prints `{"valid": true, "order": [child_ids...]}` on success. Invalid JSON/contracts fail. The returned topological order does not require independent children to execute serially.
- `publish FILE`: explicit GitHub mutation; validates again, creates children and updates the existing parent. Prints JSON containing the receipt, child refs and `complete` status. No dry-run, resume, force or repo flags exist.
- Direct module spelling is also supported: `python3.12 -m runner.epic validate PLAN.json`.

Before planning: read repository instructions, primary files, pinned evidence, prior issues/PRs/commits. Resolve mechanisms, design choices and unknowns. If one session suffices, host policy says to execute the task instead of splitting; otherwise produce 2–5 independently shippable slices.

## Exact plan fields

Objects require exactly the listed keys; no extra keys. Text must be meaningful and nonblank, not a placeholder such as `TBD`, `TODO`, `unknown` or `n/a`. All text arrays are nonempty; only `depends_on` may be empty.

| Field | Contract |
| --- | --- |
| `parent` | Existing `owner/repo#number`; positive issue number. |
| `objective` | Overall goal; retain the original intent. Publisher writes this into the parent's goal. |
| `acceptance` | 1–5 strings, exactly the original parent acceptance texts in original order. Publication checks equality; local validation cannot. |
| `complexity` | Five dimensions below, plus integer `calculation` and text `split_rationale`. |
| `children` | 2–5 child objects using every field below. |

| Child field | Contract |
| --- | --- |
| `id` | Unique identifier matching `[a-z][a-z0-9_-]*`. |
| `title`, `objective` | Exact issue title and bounded executable objective. |
| `repo` | `owner/repo`; same repository as parent, compared case-insensitively. Cross-repo children are rejected. |
| `acceptance` | 1–5 strings; at least one includes `CHECK:` followed by the exact verification command or URL. Specify expected results. |
| `context` | Exactly `requirements`, `evidence`, `prior_work`, each a nonempty string array. Include full requirements, pinned sources, relevant files and prior decisions; no reconstruction by executor. |
| `files` | Nonempty array of exact normalized relative file paths; exclusive ownership across all children. No absolute paths, `..`, globs, backslashes, `.` or duplicate ownership, even with a dependency. |
| `constraints` | Nonempty string array of boundaries and non-goals. |
| `steps` | Nonempty string array: chosen mechanism, ordered actions, commands and expected results; no deferred design decisions. |
| `done` | Nonempty string array defining delivered artifacts and completion evidence. |
| `resources` | Exactly `executor` (text naming the executor/resources needed) and `tools` (nonempty string array). |
| `depends_on` | Array of objects containing exactly `id` and meaningful `reason`; empty means parallel. |
| `covers` | Nonempty array of 1-based parent acceptance indices. Every parent condition must be covered by at least one child. |

### Estimated complexity rubric

Each of `size`, `risk`, `files`, `dependencies`, `unknowns` contains integer `score` (0–3) and concrete `evidence` text. `unknowns` also requires `resolved: true`, with evidence explaining resolution.

| Score | Meaning |
| --- | --- |
| 0 | None |
| 1 | Low |
| 2 | Moderate |
| 3 | High |

- `size`: amount of work; `risk`: failure impact; `files`: scope of touched files; `dependencies`: genuine prerequisites; `unknowns`: uncertainty encountered and resolved.
- `calculation`: exact sum of the five scores, 0–15. This is an estimate, never a measurement.
- `split_rationale`: evidence-based explanation of why the chosen 2–5 slices fit the estimate, ownership and resource needs.
- Implementation defines no numeric file-count thresholds or total-to-child-count formula. Do not invent one. Validation enforces scores, sum and text presence; it cannot assess the evidence or resolution claims.

### Schema example

Illustrative plan for a hypothetical parent whose sole original acceptance text is exactly `Both guides explain their commands.` Replace its ref, scope and evidence before use; do not publish this against #1505.

```json
{
  "parent": "ariaxhan/nexus-office#1505",
  "objective": "Document two independent operator workflows.",
  "acceptance": ["Both guides explain their commands."],
  "complexity": {
    "size": {"score": 1, "evidence": "Two bounded documentation slices."},
    "risk": {"score": 1, "evidence": "Incorrect instructions can mislead operators; no runtime changes."},
    "files": {"score": 1, "evidence": "Two exact Markdown paths, one per child."},
    "dependencies": {"score": 0, "evidence": "Neither guide consumes the other's output."},
    "unknowns": {"score": 0, "evidence": "Both CLI contracts have been read; no design choices remain.", "resolved": true},
    "calculation": 3,
    "split_rationale": "Two independent guides permit separate execution with no shared files."
  },
  "children": [
    {
      "id": "planner-guide",
      "title": "Document epic planner",
      "repo": "ariaxhan/nexus-office",
      "objective": "Write the epic planner command guide.",
      "acceptance": ["Guide covers prompt, validate, publish and recovery.", "CHECK: python3.12 -m runner epic --help exits 0."],
      "context": {
        "requirements": ["Document commands and immutable-plan retry behavior."],
        "evidence": ["Read runner/epic.py in the assigned checkout before writing."],
        "prior_work": ["The planner CLI is implemented; this slice changes documentation only."]
      },
      "files": ["docs/epic-planner.md"],
      "constraints": ["Change only the owned guide; do not publish issues."],
      "steps": ["Read runner/epic.py and runner/sdk_policy.py; document their contract, run the acceptance command and return its output."],
      "done": ["Guide and exact successful verification output returned."],
      "resources": {"executor": "One documentation agent", "tools": ["Local source reader", "Python 3.12"]},
      "depends_on": [],
      "covers": [1]
    },
    {
      "id": "runner-guide",
      "title": "Document runner command discovery",
      "repo": "ariaxhan/nexus-office",
      "objective": "Write the runner command discovery guide.",
      "acceptance": ["Guide explains runner help output.", "CHECK: python3.12 -m runner --help exits 0."],
      "context": {
        "requirements": ["Document command discovery from the existing CLI."],
        "evidence": ["Read runner/__main__.py in the assigned checkout before writing."],
        "prior_work": ["Runner dispatch already exists; no implementation change is needed."]
      },
      "files": ["docs/runner-command-discovery.md"],
      "constraints": ["Change only the owned guide; do not publish issues."],
      "steps": ["Read runner/__main__.py; explain help and command discovery, run the acceptance command and return its output."],
      "done": ["Guide and exact successful verification output returned."],
      "resources": {"executor": "One documentation agent", "tools": ["Local source reader", "Python 3.12"]},
      "depends_on": [],
      "covers": [1]
    }
  ]
}
```

For a real handoff, pin evidence to the relevant commit/path or supplied immutable artifact and give all implementation decisions explicitly. The example illustrates structure, not proof of brief quality.

## Ownership, dependencies and proof

- One child owns each writable file. Reading another child's files is context, not ownership. Dependencies never authorize overlapping edits.
- Add `{"id": "producer", "reason": "Consumes the schema produced by producer."}` only when completion genuinely requires that child first. The reason must name the needed output; ordering for convenience is insufficient.
- References must name another child ID; unknown, repeated, self and cyclic edges fail validation. Never make a child depend on the parent. Independent children use `[]` and may run in parallel under the existing DAG scheduler (#1503).
- Publication translates child edges into `Depends on owner/repo#number: reason`; the parent depends on every child. Leave the parent open until actual child completion.
- Validation checks structure. It does not run acceptance commands, inspect files, verify evidence, judge whether an edge is justified or prove a brief is executable.
- Original #1505 live acceptance still applies: split a real complex issue; give a fresh agent only one child body; require it to execute without additional context or interpretation and pass acceptance. Retain that execution evidence. Successful validation or publication alone does not satisfy this bar.

## Publication effects and recovery

- Publisher uses the canonical issue-record renderer/publisher, creates children in topological order, copies the parent's original requests verbatim into each child, and records implementation details as Interpretation.
- Parent update links every child, adds dependencies and complexity/planned-acceptance evidence, and sets its goal to `objective`. Original acceptance texts, completion states and request provenance remain authoritative and unchanged. Legacy migration retains the entire original body verbatim; a legacy parent needs 1–5 acceptance checkboxes or explicit migration first.
- Publication is serialized per plan by a lock. Receipt: `$RUNNER_HOME/epic-plans/<digest>.json`; default home: `~/Library/Application Support/runner`. The digest is SHA-256 of the plan serialized with sorted object keys. Array order and text changes change identity; JSON whitespace does not.
- Receipt records the immutable plan, original parent/base, child refs, rendered records and `complete`. Atomic receipt writes use mode `0600`; retain receipts and the same `RUNNER_HOME` across retries.

After interruption or partial failure, rerun the same command with the same unchanged plan and home:

```sh
python3.12 -m runner epic publish PLAN.json
```

- Existing recorded children are checked against their live contracts before continuation. Missing receipt entries are recovered by exact `runner.epic/v1:<digest>:<child-id>` artifact markers through paginated REST reads, including closed issues, rather than GitHub search. A matching issue is reused only if its extracted contract matches.
- Each child is checkpointed; the parent update follows all children. A retry can finish a failed parent update without recreating children.
- A completed receipt is returned only after checking its stored contracts against live issues, including open child state. Drift, mismatched recovered contracts or duplicate markers require inspection and reconciliation before retry.
- Parent publication uses the saved base for the canonical publisher's conflict checks. Inspect concurrent parent edits rather than overwriting them blindly.
- Do not edit the plan, delete receipts or switch homes to force a retry: that can create a new publication identity or lose recovery state. There is no rollback command; created issues remain after partial failure. Preserve the receipt, refs and error for the coordinator when reconciliation is needed.
