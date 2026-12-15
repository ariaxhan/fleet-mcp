# Runner repair and approval comparison

Owner: Nexus Office chat. Issue: nexus-office #1276. Evaluated: 2026-12-15.

**Verdict: adapt the observation-first policy evaluation practice; do not adopt Claude Ship.**
The repair worker already lacks host publication authority. Two narrower gaps remain:
the trusted publisher both repairs stale ancestry and publishes, and the mapped
publication/completion gates have no observation-only policy evaluation. This is
a comparison and recommendation; no runner behavior or gate changes are authorized here.

## Evidence boundary

- Office source: `d46d1b242f8963b0fb9f49d861c6557ec7fba3cf`.
- SDK pinned by `requirements-runtime.in` and `.txt`:
  `074356cfc7fad5977cf0a1558f6ab13e1b61e2e2`. SDK references below mean that revision,
  inspected directly with `git show` from the local runner-sdk repository.
- The available Python installation instead reports SDK
  `0feb36018d22565f521409f71f24afabd22f45c2` in its `direct_url.json`.
  Installed code is not substituted for the pin. Neither installed metadata nor this
  source inspection proves which revision a running daemon has loaded.
- [Anthropic announcement, November 23, 2026](https://claude.com/resources/articles/introducing-claude-ship),
  retrieved December 15: PR Steward repairs failing checks, conflicts and feedback;
  it is designed not to approve or merge. Claude Approvals applies repository policy;
  observe-only evaluation is recommended before requiring its approval through branch protection.
  These are vendor-described capabilities, not independent effectiveness evidence.
- Scope: the issue's runner path and its bound SDK. `docs/self-repair.md` describes
  Tower recovery; that architectural contract does not establish that every runner
  publication below receives an independent code review. Live branch protection,
  approval history and production rollout receipts were not inspected.

## Repair-to-gate map

| Step and authority | Runner evidence and behavior | Comparison with Ship |
| --- | --- | --- |
| Failure accounting and another repair attempt | SDK `loop.Runner.finish`, `three_strikes`, `file_root_cause`: failures are accounted, repeated signatures/budgets stop ordinary retries, and a validated root-cause issue can be filed. `judge` routes failed verification through `finish`. | Repair orchestration; filing or retrying does not approve a PR. |
| Worker edits, tests and commits | `runner/sdk_policy.py:LAND` instructs the worker to test, commit named paths and return its SHA; no push, deploy, land or issue closure. `runner/lane_boundary.py:launch` confines execution and says the trusted runner publishes. | Closest to Steward's repair role. Instructions plus confinement separate worker execution from host publication. |
| Host publication preflight | `sdk_binding._epic_judge` calls `check_publication`, then `publish`, before the SDK judge. `lane_boundary.check_publication` binds canonical custody and inspects protected changes inside the sandbox. | Deterministic authorization gate, not a semantic approval review. |
| Host stale-base repair | `lane_boundary.publish` calls `_rebase_onto` under the publication lock. It replays the immutable original range onto freshly fetched upstream in isolated scratch Git; conflicts, rewritten ancestry and merge commits fail closed. Replayed tree must match the computed merge tree. | **Repair-and-publication coupling:** the trusted publisher repairs ancestry, then calls `land` itself. It is not a separate repair-only Steward. No automatic conflict-resolution agent is present in this step. |
| Host landing | `runner/land.py:land`: resolve immutable SHA, fetch default branch, require forward ancestry and retained lane base, reject protected paths, push exact SHA. `check_protected_paths` examines every introduced commit, including reverted protected edits; runner, SDK, hooks, workflows and CODEOWNERS require owner publication on self-hosting repos. | The publisher applies these gates and advances the default branch directly. This is integration authority, though it does not create a GitHub PR approval or merge commit. |
| Completion verification | SDK `loop.verify` first requires the commit on origin/main, then checks registered workspace verification or URL/text/fresh capture evidence. `Runner.judge` marks done and closes only after verification succeeds. `runner/verify.py:preflight` calls the same verifier with a read-only database and returns `completion=false`. | Verification is separate from worker claims, but **after publication**. It cannot serve as a pre-publication approval gate. No generic independent semantic review is required by `land`. |
| Exam and human decisions | `sdk_policy.EXAM_LAND`, `runner/propose.py`, SDK `loop.check_pr` and `Runner.judge`: an exam PR must remain open/unmerged with the claimed head; task becomes needs-person. `sdk_binding.install` supplies human-only decision patterns. `propose` refuses TBS repositories. | Explicit human-review branch; not a universal gate for ordinary repair. The host publication wrapper is separate from these SDK exam checks, so these checks alone do not prove all host publication routes preserve exam isolation. |

**Answer to “does the same component repair and approve/merge?”**
The worker is separated from the host publisher in the confined ordinary path.
The host `lane_boundary.publish → _rebase_onto → land` both repairs stale ancestry
and publishes the resulting SHA. `land` itself never rebases or resolves conflicts.
No GitHub approval submission was found in this mapped path; direct default-branch
publication is the relevant merge-equivalent authority. The host wrapper also invokes
completion judging after publication. Function separation within that host is not
independent approval authority.

## Observation-mode finding

| Gate or similarly named feature | Finding |
| --- | --- |
| `check_publication`, `_rebase_onto`, `land` | Enforce immediately by refusal/exception; no switch that records hypothetical allow/deny while retaining existing decisions. |
| SDK `loop.verify`, `Runner.judge`, exam checks and human routing | Verification failure changes the outcome; exam/human conditions change task state. No observation-only approval-policy branch found in the inspected pinned functions. |
| `runner verify --attempt … --result …` | Useful read-only candidate preflight with PASS/FAIL/TOOL_ERROR. It does not log counterfactual repository approval decisions during normal landing, and ordinary verification requires an already landed commit. |
| SDK `Runner.tick(dry_run=True)` | Returns dispatch selections instead of starting selected workers. Earlier intake, polling and trusted-host work still run; this is neither an approval-policy observer nor a generally side-effect-free rehearsal. |
| `runner/edits.py` | Actual shadow support: `NEXUS_EDITS_MODE=shadow` makes conflicting writes log `would-deny` and proceed; default `MODE='enforce'`. This is edit ownership, not repair approval or landing policy. Deployment history showing shadow preceded enforcement is not on file. |
| `runner/local_shadow.py` and `sdk_policy.SHADOW` | Optional copied-tree model comparisons; do not affect frontier delivery. No evidence of approval-policy observation. |
| Lane `approval_policy="never"` in `lane_boundary.config_text` | Tool escalation setting for confined execution, not repository approval observation. |

**Gap recorded:** observation-first repository approval evaluation is absent from
the mapped implementation. No production receipt proving such a rollout was found
in the inspected records; production observation behavior remains unconfirmed.

## Decision and limits

- **Adapt:** before introducing a new semantic approval policy, evaluate its
  hypothetical allow/deny decisions against independently reviewed repair cases;
  retain existing enforcement while measuring disagreements and missed defects.
  Bind each decision to the exact published SHA, including any rebased SHA.
  This closes the identified evaluation gap without adding another repair agent.
- Preserve the worker/host authority boundary. Treat automatic ancestry replay
  plus publication as the named exception when evaluating stricter repair-only roles;
  tree equality proves replay consistency, not semantic correctness after integration.
- No Claude Ship adoption: the announcement supplies intended behavior and vendor
  anecdotes, not an independently verified false-approval rate or evidence that it
  improves this runner. No effectiveness threshold or independent comparison dataset
  is on file. No claim that Ship catches enough mistakes is made.
- No runtime changes, policy relaxation, tool installation, deployment or external
  issue update performed. Follow-on implementation requires its own scope.

## Verification receipt

- Source-traced the Office functions above and pinned SDK `loop.py` functions;
  checked existing test assertions in `test_land`, `test_land_hook_boundary`,
  `test_protected_publish`, and `test_verify_cli`. Assertions cover exact-SHA pushes,
  hook isolation, protected intermediate revisions and read-only preflight; reading
  assertions is not a passing execution receipt.
- `npm test`: failed during import, before application tests ran. Host installation
  attempts `chmod` on `/Users/slowember/Library/Application Support/runner`, outside
  this task's writable roots (`PermissionError`).
- Targeted tests with the pinned SDK extracted under `/tmp` and isolated
  `RUNNER_HOME` also stop during import: installation tries to chmod the existing
  `/Users/slowember/Library/Logs/runner.log`. No host permissions or gates changed
  to obtain a pass. No tests are claimed passing.
- Documentation only; no screen behavior changed, so screenshot gate is inapplicable.
- Acceptance: map recorded; repair/publication coupling named; observation gap
  recorded; evidence-qualified **adapt** verdict recorded.
