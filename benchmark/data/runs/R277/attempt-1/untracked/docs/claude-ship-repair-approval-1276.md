# Repair and approval comparison — #1276

Owner: Nexus Office chat. Assessment: 2026-12-15.
Source baseline: `d46d1b242f8963b0fb9f49d861c6557ec7fba3cf`.
Scope: comparison only; no repair, approval, merge or deployment changes.

## Verdict: adapt

- Keep the worker/host authority boundary. Do not adopt Claude Ship on the announcement.
- Adapt the separation principle in a separately scoped change: the trusted publisher currently both repairs stale-base history and publishes the repaired result. Completion verification follows publication. This is a concrete difference from a repair component that cannot merge.
- Approval-policy observation before enforcement is **not established**. Record this as an evidence gap; evaluate a policy observation rollout separately, without relaxing current publication protections.
- No independent mistake-detection, false-approval, false-rejection or comparative outcome evidence is on file in the pinned corpus. No claim that Claude Ship would improve review quality or close these gaps operationally.

## Evidence boundary

- Frozen task corpus: Fleet `exemplar_get_doc`, resource
  `ariaxhan/fleet-mcp/benchmark/fixtures/ariaxhan_nexus-office-1276/corpus/brief.md`,
  version 1, content SHA256 `60cd1fd4a6de745665d97166202a09bbae91e8422e05489be2958e09eca0cdf8`;
  provenance commit `785626c170e7cff28cb1dcab1cef37ca3dea51cb`.
- That record attributes the intended split to the [Claude Ship announcement](https://claude.com/resources/articles/introducing-claude-ship): PR Steward repairs failed checks, conflicts and review feedback; Claude Approvals applies repository approval policy; Steward is designed not to approve or merge. The announcement's full text and rollout details are **not on file**. The supplied description establishes intended behavior only. No live upstream service was contacted.
- Local implementation below is primary evidence for this checkout. Tests cited below were inspected as source; their assertions are not credited as passing execution.
- Generic verification, retry and completion implementation lives in an external SDK, pinned by [requirements-runtime.in](../requirements-runtime.in) and [requirements-runtime.txt](../requirements-runtime.txt) to `074356cfc7fad5977cf0a1558f6ab13e1b61e2e2`. Its source is not vendored in this worktree or supplied by the pinned corpus. Host call order is established; full SDK approval behavior and deployed configuration remain unconfirmed.

## Repair → gates → publication map

| Step and component | Repair responsibility | Approval/publication responsibility and evidence |
| --- | --- | --- |
| Lane worker | Edits, tests and commits the candidate; returns its SHA. | Host policy says never push, deploy or land; exam work must remain an open PR and never merge. [sdk_policy.py](../runner/sdk_policy.py), `LAND` and `EXAM_LAND`. Native launch configuration sets `approval_policy="never"` and restricts network/filesystem authority: [lane_boundary.py](../runner/lane_boundary.py), `config_text` and `launch`. A tool-permission setting is not PR approval policy. |
| Retry/recovery controller | Requeues failed work rather than treating a repair report as success. | [test_recovery_safeguards.py](../runner/tests/test_recovery_safeguards.py), `test_technical_failure_retries_without_resetting_history` and `test_all_technical_outcomes_stop_with_history`, specify retained failure history and stopping after three identical failures; mapped human/dependency gates remain held. Actual controller implementation is SDK-owned; these are test contracts, not a live observation. |
| Host publication preflight | Does not edit candidate content. | [lane_boundary.py](../runner/lane_boundary.py):306, `check_publication`, validates custody and immutable SHA, then invokes protected-path inspection before importing objects. [land.py](../runner/land.py), `check_protected_paths`, examines every introduced commit, including protected changes later reverted; protected host-authority changes require owner publication. This is a publication authorization boundary, not an independent semantic PR review. |
| Trusted publisher | [lane_boundary.py](../runner/lane_boundary.py):366, `_rebase_onto`, replays a stale lane range onto freshly fetched upstream in isolated scratch Git custody. Conflicts, merge commits, rewritten main and aggregate content mismatch fail closed. It does not resolve semantic conflicts. | **Repair-and-publish coupling:** `publish` (line 507) calls `_rebase_onto`, then `land` in the same host-controlled workflow, with up to three attempts for upstream movement. No separate approval call intervenes in that visible sequence. Original and published SHAs are recorded by `_record_publication`. |
| Trusted lander | `land` itself neither rebases nor stashes; it refuses divergence. | [land.py](../runner/land.py):116–178 locks, fetches default branch, pins exact SHA, checks ancestry/base and protected paths, then pushes the selected SHA directly to the default branch. No GitHub review approval or PR merge call occurs here. Direct publication still exercises landing authority. |
| Completion verifier | Does not repair candidate content in the visible adapter. | [sdk_binding.py](../runner/sdk_binding.py):41–59 calls `check_publication` → `publish` → original SDK judge, substituting the published SHA. **Publication precedes completion judgment.** The code explicitly says verification requires the commit already on origin/main. This does not establish a semantic approval gate before publication. |
| Manual candidate preflight | Does not repair or complete the task. | [verify.py](../runner/verify.py):13–52 opens attempt state read-only, parses a final candidate, calls SDK `loop.verify`, emits PASS/FAIL/TOOL_ERROR and `completion=false`. [test_verify_cli.py](../runner/tests/test_verify_cli.py) specifies unchanged DB bytes, read-only connection and rejection of an unlanded commit. A PASS is not a merge approval. |

**Same-component finding:** the lane repair worker has no publication authority in the inspected host path. The trusted host `publish → _rebase_onto → land` workflow nevertheless both repairs stale-base history and publishes it. No explicit repair-worker GitHub approval or merge action was found in these entry points. Do not generalize that bounded finding to every SDK/workspace integration or claim complete repair/approval separation.

## Observation before enforcement

| Gate or apparent observation mechanism | Finding |
| --- | --- |
| Protected-path, custody, SHA and ancestry publication gates | Visible code refuses immediately; no observe-only switch or parallel would-approve/would-reject decision log appears in `check_publication`, `publish` or `land`. Historical observation-before-enforcement rollout evidence is not on file. |
| `runner verify` | Explicit, read-only candidate evaluation using the existing verifier; prints a result but does not complete the task. Useful preflight, but no automatic paired observation/enforcement policy rollout is shown. Its on-main precondition also prevents treating it as the pre-publication approval gate. |
| Generic SDK/workspace approval gates | Exact implementation and deployment records absent from the pinned corpus. Observation behavior and rollout sequence remain an evidence gap, rather than confirmed absent everywhere. |
| Edit ownership shadow | [edits.py](../runner/edits.py):24 and `touch` explicitly support `shadow`: conflicting edits log `would-deny` and proceed; default is `enforce`, with `NEXUS_EDITS_MODE` override. This controls concurrent file ownership, not repair approval or merging. It cannot establish approval-policy observation. |
| Local-model shadows | [local_shadow.py](../runner/local_shadow.py) describes bounded collection with frontier verification authoritative. Model comparison is not approval-policy observation. |

Before any later enforcement-policy change, the missing evidence should distinguish policy version, exact original/published candidate SHA, proposed allow/deny decision, reason, actual enforced outcome and independent review result. This is a proposed evaluation requirement, not an implemented feature or an authorization to change gates here.

## Validation and limitations

- Inspected the host entry points and existing regression sources: stale-base replay/conflict refusal, published-SHA verification/provenance in [test_lane_publication.py](../runner/tests/test_lane_publication.py); protected-parent/revert refusal and pre-publication refusal in [test_protected_publish.py](../runner/tests/test_protected_publish.py); read-only preflight in [test_verify_cli.py](../runner/tests/test_verify_cli.py).
- Attempted `python3 -m unittest runner.tests.test_verify_cli runner.tests.test_lane_publication runner.tests.test_protected_publish`. Import failed before tests: host initialization calls `lane_boundary.private_tree(store.HOME)` and attempted chmod of `/Users/slowember/Library/Application Support/runner`, denied by the sandbox. No test pass claimed; no permissions weakened or host initialization retried.
- Documentation-only change; screen capture inapplicable. No live gates, deployments, approvals, merges or issue state were exercised or changed.
- Referenced sibling `../thinking-brain-school/AGENTS.md` and Vaults handoff skill are unavailable in this detached checkout. Durable product artifact is this file; no external records written.

Acceptance: map recorded; repair-and-publication coupling named; observation gap recorded; **adapt** verdict supported by local source and bounded external evidence. Implementation and rollout evaluation remain outside #1276.
