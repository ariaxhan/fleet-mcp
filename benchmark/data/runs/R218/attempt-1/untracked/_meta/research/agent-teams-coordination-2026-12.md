---
topic: agent-teams-coordination
status: thin
last_updated: 2026-12-14
channels_run: [local-verdict-history, local-reports, pinned-task-brief]
entries: 9
---

# Agent Teams coordination failure-mode map

## TL;DR

**REVISE: establish an incident baseline and verify the native primitive before proposing adoption.** Direct peer messages and shared task ownership plausibly shorten discovery of duplicate work and interface disagreements. They do not establish that a completion claim is true, enforce file ownership, or resolve Git lifecycle failures. Keep AgentDB contracts, file-disjoint lanes, a single merge authority, and adversary verification. Do not change `skills/orchestration/SKILL.md` or file an adoption follow-up on this verdict.

This is a research deliverable, not an integration proposal approved for execution. Coverage is **thin**: fewer than ten independent failure patterns, no native runtime experiment, no measured Agent Teams token usage, and no raw coordination-phase FAIL in the available verdict export. Absence from this export does not establish absence from KERNEL history.

## Scope, method, and provenance

Reviewed: 2026-12-14; tier: 1 (bounded, reversible documentation); scope: one new research file. Success means comparing actual available incidents with plausible prevention mechanisms, stating costs and uncertainty, and making a rejectable recommendation without production changes.

The requested `deep-diver` spawn was attempted but failed before execution: `failed to load model context ... invalid thread-store request: no rollout found`. The parent followed its failure-first research role inline, reading [the role](../../agents/deep-diver.md), [research protocol](../reference/research-failures-first.md), [build methodology](../../skills/build/SKILL.md), and [verdict format](../../skills/tearitapart/SKILL.md). No independent agent review occurred. The usual live GitHub/production channels were replaced with local verdicts/reports to obey the user's prohibition on live upstream services. No external channel results are implied.

Sources inspected:

- **S1:** [AgentDB JSON export](../agentdb/agent.db.json), SHA-256 `08cf678f9ea7e8cebb6730f8c2bbd36a32f77a71c71737d11d6f27ead413b769`. Select `tables.context` where `type == "verdict"`; use IDs below as stable record locators. There are 18 rows: 8 `pass`, 6 `fail`, 2 `--help`, 2 `p`. The last four are not valid binary verdicts. No context row contains `coordination`; no dedicated verdict table exists. The errors table has 90 rows; a `domain: coordination` label alone does not prove an inter-agent cause.
- **S2:** [Migration-drift adversary report](../reports/adversary-agentdb-migration-drift.md), lines 13–20: coordination scope and claims pass. Its timestamp FAIL is a data-correctness finding, not overlap. A case-insensitive search across `_meta/reports/` for coordination/overlap/duplication did not yield a pasted coordination-phase FAIL. Duplication in retrieval/DB reports concerns stored insights, not duplicate lane implementation.
- **S3:** [April coordination research](coordination-failure-research-2026-04.md), “Kernel Telemetry (Internal)”: retrospective summary of worktree scope creep, parallel bug duplication, false claims, and H093 impact. This is historical summary evidence, not incident-level traces. Its external citations were not revalidated.
- **S4:** [Lane worker](../../agents/lane-worker.md), role and constraints: explicitly does not coordinate; collisions stop and report. [Adversary](../../agents/adversary.md), coordination phase: checks overlap, actual bodies behind claims, scope drift, and duplication. [AGENTS.md](../../AGENTS.md), git/wip and I0.14: single merge authority and opt-in worktrees. Governance cites 60 worktree branches/949 commits/zero merges; underlying logs are not present in this investigation.
- **S5:** Fleet's isolated pinned document `ariaxhan/fleet-mcp/benchmark/fixtures/ariaxhan_kernel-claude-276/corpus/brief.md`, version 1, content hash `780a247aa25df480d841f71017537757a50686c73d8daa8ce31bdcd30464108a`, provenance commit `11f464330acaaeb66793d16919ecb2c0c35b05bf`. The available document list contained only this brief. It repeats the request; it does not contain the linked external sources. No other namespace or live upstream was contacted.

The `agentdb recall` attempt printed its header and exited 126; the exported JSON was read directly instead. Global mutable stores were not used as evidence. End-of-task continuity is recorded below rather than attempting writes outside the detached tree.

## Current model versus proposed mechanism

Current lanes get exact file globs, a pilot, failure conditions, and preloaded context, then checkpoint to AgentDB. Collisions escalate; the orchestrator lands changes and the adversary checks coordination before code review. This offers durable provenance and verification, but the lane role intentionally supplies no peer negotiation step. It is too strong to claim all KERNEL agents are universally blind: the claim here concerns this lane-worker protocol.

For the counterfactual only, assume the user-described native model: a shared task list with claims plus direct teammate mailboxes, enabled experimentally through `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS`. Neither the exact claim atomicity nor delivery/acknowledgment semantics were verified. A task claim is not a file lock. A delivered message is not necessarily understood or reflected in code. “Could prevent” below requires agents to send the relevant fact before dependent work begins and recipients to act on it.

## Failure-mode table

Rows are distinct mechanisms, not nine proven coordination incidents. Evidence classes prevent retrospective summaries and raw errors from being counted as controlled native-team results.

| # | Observed symptom and source | Root cause supported by record | Agent Teams counterfactual | Residual control / minimal response |
|---|---|---|---|---|
| 1 | Worktree scope creep, historical summary S3; adversary's scope rule S4 | Ownership boundary violations are reported, but incident diff absent | Shared ownership and early “I need this file” messages might expose a collision before edits; no demonstrated prevention | Contract globs and enforced write boundaries; stop/escalate ownership changes |
| 2 | Parallel bug duplication, historical summary S3 | Redundant parallel effort reported; task-level trace absent | Shared claims plausibly prevent two workers claiming the same clearly identified task. Differently named tasks can still duplicate code | Lead validates decomposition; compare diffs; one landing authority |
| 3 | False completion claims, S3; S4 describes drag-and-drop claim backed only by types | Receipt differs from implementation body | Peer challenge could detect it earlier if another agent inspects the body. Mailbox and task completion state alone cannot prove behavior | Open actual implementation and exercise live path; preserve adversary claim audit |
| 4 | Worktree branch conflict, S1 `errors.id=10`, 2026-07-17: `fatal: 'main' is already used by worktree` | Git branch/worktree occupancy; concurrency causality not established | Ownership announcement might avoid an attempted checkout if occupancy is known; task list is not Git state enforcement | I0.14; inspect Git state, avoid worktree-per-agent reflex |
| 5 | Checkout blocked by dirty `_meta/.session_id` and AgentDB JSON, S1 `errors.id=24`, 2026-08-05 | Shared mutable working state would be overwritten | “Do not switch branches yet” could prevent timing conflict; cannot make dirty files safe to overwrite | Single authority handles branch transitions and preserves local state |
| 6 | Reviewer FAIL versus validator PASS on identical head `31c24887…`, S1 `VD-20260710224130-28699-9594` and `VD-20260710224138-28816-17231` | Reviewer reproduced broken bounded-ledger lifecycle while validator trusted green gates; different instruments | Direct reproduction exchange could align verdicts sooner. This is not proof that missing messaging caused the disagreement | Pin head and acceptance criteria; reconcile executed repros before landing; peer consensus cannot replace evidence |
| 7 | Hook ledger/schema mismatch and false-green regression, same reviewer FAIL as row 6 | Tab-delimited transport corrupts control characters; emitted `ts` violates receipt schema; intermediate failures masked | Hook/schema/test owners might exchange interface examples early; conditional benefit only, no lane topology recorded | End-to-end hook→ledger→deactivate→receipt validation, error propagation tests |
| 8 | Deactivate malformed-input acceptance and duplicate receipt entries on retry, S1 `VD-20260710224653-57977-6253` | Nontransactional mutation before projection; not recorded as coordination FAIL | Mailbox adds no automatic transactional or idempotency guarantee; communicating the invariant could help design only | Fail-closed parsing and transactional/idempotent lifecycle; preserve failure-path verification |
| 9 | Unable to open AgentDB, S1 `errors.id=1`, 2026-07-02 | Storage/path accessibility failure; generic coordination domain label overstates what is known | Mailbox might convey a blocker while AgentDB is down, but cannot restore durable history and could create divergent state | Stop gated work, repair storage, reconcile authoritative record before resuming |

Rows 6–7 share a review cycle and must not be counted as two independent incident trials. Rows 4, 5, and 9 are raw tool failures, not evidence of teammate misalignment. S2 provides a negative control: scope verification passed while timestamp normalization lost malformed/empty values. Messaging would not inherently catch that defect either.

## External evidence: verification boundary

The following are source leads supplied by the user, not independently read evidence in this constrained run:

| Source | Supplied claim | What remains unresolved |
|---|---|---|
| [Official Agent Teams docs](https://code.claude.com/docs/en/agent-teams) | Experimental, off by default; shared tasks and direct mailboxes | Supported version, ownership races, delivery guarantees, restart/resume, cleanup, permissions, actual token accounting |
| alexop.dev, “From Tasks to Swarms: Agent Teams in Claude Code” | Experience report about native teams | Exact article URL/content and reproducible observations unavailable in pinned corpus |
| fastero.com, “Claude Code Agent Teams: how they work… and when they waste tokens” | Lightweight work may waste tokens | Workload, model, team size, baseline and measured cost unavailable |
| [arXiv 2610.32060](https://arxiv.org/abs/2610.32060) | Brief attributes ~79% of failures in 1,600+ traces to design/specification plus misalignment, Nov 2026 | Paper identity, version, taxonomy, denominator and result not verified |
| [arXiv 2610.19342](https://arxiv.org/abs/2610.19342) | Agent-to-agent taxonomy for private-state systems | Paper identity, private-state threat model and applicability not verified |

Even if the reported percentages are verified later, taxonomy prevalence is not an intervention trial. Design/specification defects are not all repaired by communication. H093's share of **impact** and the reported MAST share of **failures** use different denominators; neither estimates Agent Teams' preventable fraction or return on cost.

## Token and complexity cost at 2–4 lanes

No local native-team run or token telemetry is available. These are illustrative accounting assumptions, not empirical cost estimates or vendor pricing.

Let `n` be worker lanes (lead excluded), `m` directed peer messages, `b` generated tokens per message, `r` the mean number of model input consumptions per message, `s` task-state tokens consumed per lane per refresh, and `k` refreshes. A first-order additional communication budget is `m*b*(1+r) + n*s*k`, before reasoning, tool envelopes, lead context, idle turns, retries and initial teammate context. Repeated context ingestion may make actual input cost much higher. Compare against the same number of existing lanes: their normal implementation contexts are already a baseline cost, not wholly new overhead.

Example: one peer message per ordered worker pair (`m=n*(n-1)`), `b=150`, `r=1`, `s=100`, `k=2`:

| Worker lanes | Unordered peer relationships | Directed messages | Modeled extra tokens |
|---|---:|---:|---:|
| 2 | 1 | 2 | 1,000 |
| 3 | 3 | 6 | 2,400 |
| 4 | 6 | 12 | 4,400 |

Two exchanges per pair double the message term, not the task-refresh term. These figures exclude lead-worker traffic in both models. A direct message can replace worker→lead→worker relay rather than add traffic; net cost might decrease for repeated interface negotiation. For truly independent lanes it buys little, so unsolicited broadcasts likely add cost. No dollar estimate is defensible without input/output/cached token counts, model pricing and elapsed-time measurements.

Complexity added: two task-state systems to reconcile, unclear authoritative completion, asynchronous ordering/stale messages, unread or unacknowledged blockers, team startup/shutdown and experimental-version drift. Private peer agreements can silently change contracts. Preserve AgentDB as durable authority; peer requests must not grant file ownership or permission to land. Keep worktree choice independent from messaging choice: native teams do not justify changing I0.14.

## Alternatives and verdict

1. **Keep current protocol unchanged.** Lowest added cost, but retains late discovery of duplicate tasks and interface disagreement.
2. **Add bounded peer visibility while retaining contracts.** Candidate for later evaluation: ownership announcement, interface/blocker messages, durable contract amendments through the lead, unchanged verification. Could be evaluated with existing messaging or native teams; isolates whether communication itself helps.
3. **Adopt native autonomous task claiming as the default.** Reject now: source semantics and net benefit unverified; creates a second authority and does not address several observed failures.

Option 2 is the simplest research direction, not authorization to implement it. The next necessary revision is better evidence, rather than an orchestration edit.

### Big 5 (research-quality interpretation)

- input_validation: **fail** for adoption evidence; official semantics and external numerical claims not verified.
- edge_cases: **pass for research coverage**; ownership races, unavailable durable store, stale messages, private agreements and restart questions named, not tested.
- error_handling: **pass for disclosure**; missing channels and failed spawn are explicit; no fallback weakens existing gates.
- duplication: **pass**; independent patterns separated from repeat reviews; task ownership and code duplication distinguished.
- complexity: **fail** for adoption readiness; no measured communication budget or authoritative-state reconciliation.

Security and testing for an integration remain unverified. No claim of passing production Big 5/security gates is made by these documentation checks.

### Verdict: REVISE

**REVISE: verify source/runtime semantics and assemble incident-level counterfactuals before recommending native teams.** Two fixable evidence gaps block PROCEED: unverified prevention semantics and unmeasured net cost. RETHINK would overstate the case against a plausible bounded messaging benefit. PROCEED would overstate the available evidence for adoption.

### Action items / pre-flight checklist

- [ ] Obtain pinned copies of official documentation and the named external reports, with version/date and exact statistics; resolve taxonomy scope before using percentages.
- [ ] Retrieve actual coordination FAIL traces (contract, lane scopes, timestamps, diffs, repro and outcome). S1's absence is a coverage gap. Do not manufacture ten independent cases from repeated review findings.
- [ ] For each replay, identify the earliest fact a peer could send, intended recipient, whether that fact was knowable then, and what enforced action would change the outcome.
- [ ] Verify claim collision, message delivery/acknowledgment, interruption/resume, cleanup and permission semantics in a disposable environment before any implementation trial.
- [ ] Define a capped, separately authorized comparison on matched 2-, 3-, and 4-lane tasks: existing baseline versus bounded peer messaging. Include duplicate-task and interface-mismatch cases plus independent-lane controls. Measure correctness, scope breaches, duplicate effort, rework, total/cached input/output tokens and elapsed time.
- [ ] Predeclare success: no weakened verification or ownership controls; reproducible earlier detection on target cases; total cost plus rework improves against the same-lane baseline. Set numeric budget and acceptable tradeoff before running, not after observing results.

No adoption follow-up issue was filed because this verdict is REVISE. No live GitHub interaction, integration change, deployment or runtime claim is part of this deliverable.

## Continuity record

Did: inspected pinned brief, local AgentDB export, reports and coordination governance; produced this thin map and REVISE verdict. Learned: mailbox visibility targets early discovery, whereas truth of claims and durable landing require separate instruments; generic coordination error labels are insufficient incident evidence. Next: obtain pinned external source contents and raw coordination traces, then assess a budgeted trial. Blocked: deep-diver runtime launch, unavailable external source contents under no-upstream restriction. AgentDB write-end was not executed because the available CLI exited 126 and mutation outside this isolated tree is prohibited; this document preserves the handoff without modifying the export.
