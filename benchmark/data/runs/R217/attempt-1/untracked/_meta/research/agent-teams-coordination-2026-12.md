---
topic: agent-teams-coordination
status: thin
last_updated: 2026-12-14
channels_run: [A, D]
entries: 8
scope: research-only; no production changes
requested_model: inherited intentionally
requested_effort: inherited intentionally
observed_model: unavailable
observed_effort: unavailable
---

# Agent Teams against KERNEL's actual coordination failures

## TL;DR

**REVISE: establish a measured need before adopting native Agent Teams.** Shared ownership and dependency state could reduce duplicate task claims and relay delays. The inspected KERNEL history principally requires file ownership, truthful completion checks, correct integration, and independent verification; messaging does not enforce those properties. Evidence is **thin for KERNEL coordination incidents**: eight distinct comparisons below include governance anecdotes and negative controls, rather than eight proven native-Team-preventable incidents. No production change or follow-up implementation issue is justified by this review.

## Scope, provenance, and success criteria

Question: would Claude Code's shared task list/direct mailbox prevent the *same* failures KERNEL has logged, with acceptable cost at 2–4 lanes? Success means an evidence-linked counterfactual per case, verified requested references, explicit uncertainty, and a rejectable recommendation. Only this document is authorized for repository output. Research channels A (project issues) and D (case studies/papers) ran concurrently; temporary channel notes were read before synthesis. No Claude Code team was launched and no runtime bug was reproduced.

`agentdb recall` returned no entries. This does **not** mean history is absent: the checkout supplied `_meta/agentdb/agent.db.json`, not the historical SQLite database. A deterministic JSON parse found 190 context records, **18 records with type=verdict**, 90 errors, 67 learnings, 2,229 events, and 1,730 memory events. Hypotheses, experiments, and execution_traces are empty. Of the 18 verdicts, eight say `pass`, six `fail`, two `p`, and two `--help`; the latter four are not normalized verdict evidence. Records are identified below by ID and snapshot line; no new CLI checkpoint is treated as historical evidence.

H093's “4.3x” and “52.5% of hit impact” appear in [agents/adversary.md:50](../../agents/adversary.md#L50) and the [April research summary:14](coordination-failure-research-2026-04.md#L14). Neither the original H093 row nor its impact denominator is available in this snapshot. Those figures cannot be recalculated, converted into incident rates, or used as measured expected benefit. The cached summary identifies scope creep, parallel bug duplication, and false claims; it does not supply their individual incident traces.

## Native mechanism, bounded to what documentation establishes

The [official documentation](https://code.claude.com/docs/en/agent-teams) describes independent contexts, shared task states/dependencies, locking of task claims, and peer mailboxes. Claim locking protects one task identity, not semantically duplicate tasks or file ownership. Sent indicates mailbox-write success. Task tools are conditional. Named ordinary subagents can also message peers, so messaging alone is not a unique Teams advantage. Teams remain experimental; documented limits include stale task status, missing teammate restoration on resume, same-file overwrites, and premature lead completion. Interactive spawning is required; `-p`/SDK sessions use ordinary subagents. These are documented capabilities/limits, not this review's runtime measurements.

## Failure-mode table: same-case counterfactuals

“Plausible” means a mechanism-level hypothesis, not demonstrated prevention. Local source links use repository-relative paths plus line anchors; line numbers refer to the inspected snapshot.

| # | Evidence class and actual symptom | Source | What task list/mailbox plausibly changes | What still has to prevent or detect it |
|---|---|---|---|---|
| 1 | **Logged KERNEL error:** checkout refused because `main` already belongs to `/private/tmp/kernel-811`; no demonstrated lost work | Snapshot [errors id10:1976](../agentdb/agent.db.json#L1976), 2026-07-17 | An owner can announce branch occupancy before another checkout. No evidence missing communication caused this event. | Git/worktree inventory and one landing authority. Task claiming does not reserve branches. |
| 2 | **Logged KERNEL error:** checkout would overwrite dirty `_meta/.session_id` and AgentDB snapshot; Git aborted | Snapshot [errors id24:2102](../agentdb/agent.db.json#L2102), 2026-08-05 | A lane can notify the lead that shared metadata is dirty. | Preserve/check working state before switching. Messaging provides neither isolation nor atomic checkout. |
| 3 | **Logged verdict inconsistency:** same SHA `31c2488` receives reviewer FAIL and validator READY/PASS seconds apart; reviewer reproduces broken bounded receipt lifecycle despite reported 61/61 tests | [VD-20260710224130-28699-9594:518](../agentdb/agent.db.json#L518), [VD-20260710224138-28816-17231:534](../agentdb/agent.db.json#L534) | Directly transmitting the reproduction plus blocking dependent release work could expose stale/incompatible gate conclusions sooner. | Reconcile gate scope, pin SHA and evidence, resolve failed reproduction. A task marked complete cannot adjudicate contradictory technical evidence. This is status inconsistency, not proof the agents lacked messaging. |
| 4 | **Logged negative control:** manifest option validation, malformed ledger, ignored skill pins, retry/idempotency defects survive green focused tests and multiple repair rounds | [VD-20260710223308-94820-18227:486](../agentdb/agent.db.json#L486), [VD-20260710224653-57977-6253:550](../agentdb/agent.db.json#L550), eventual [APPROVE:566](../agentdb/agent.db.json#L566) | Faster transfer of failing reproductions might shorten repair latency. This is the same repair sequence as row 3, not an additional communication incident. | Input validation, transactional updates, failure-path tests. Neither additional peers nor mailbox transport establishes these. |
| 5 | **Report negative control:** migration review explicitly passes scope and claimed-function verification, but fails timestamp corruption; 233 tests pass | [migration report:13](../reports/adversary-agentdb-migration-drift.md#L13), [failure:42](../reports/adversary-agentdb-migration-drift.md#L42) | No identified coordination deficit to repair. | Exercise malformed input through actual preflight. Counting this FAIL as a coordination failure would misclassify the evidence. |
| 6 | **Logged report:** verified work remained uncommitted (#196); stale local main differed from remote; branch audit found accumulated obsolete work | [branch audit:23](../reports/2026-08-09-branch-and-defect-audit.md#L23), [branches:46](../reports/2026-08-09-branch-and-defect-audit.md#L46), [divergence:88](../reports/2026-08-09-branch-and-defect-audit.md#L88) | Explicit integration task/owner and a dependent verification task could make the missing landing step visible. | Inspect commit/remote/live state. Task completion remains an assertion; messaging cannot merge or verify remote ancestry by itself. |
| 7 | **Governance/research anecdotes:** worktree scope creep, parallel duplicate bugs, false drag-and-drop claim backed only by type definitions; broad worktree contamination learning | [April summary:19](coordination-failure-research-2026-04.md#L19), [adversary:53](../../agents/adversary.md#L53), [snapshot learning:25027](../agentdb/agent.db.json#L25027) | One task owner could prevent two agents claiming the *same listed task*. A peer can flag an approaching overlap earlier. | Scope/overlap checks and reading output bodies. Locks do not deduplicate separately authored tasks, confine edits, or make completion truthful. Individual historical traces are unavailable here. |
| 8 | **Governance aggregate, with cross-project corroboration:** WIP rule cites 60 branches/949 commits/zero merges versus ~50 landed lanes; separate Vaults/CodingVault learning records cherry-picked duplicate histories and 46 stranded commits | [AGENTS.md:165](../../AGENTS.md#L165), [LRN-20260810111330-448-405:25506](../agentdb/agent.db.json#L25506) | A shared integration queue may reduce forgotten ownership. No evidence establishes that replacing transport changes landing behavior. | One merge authority, ancestry/content verification, bounded WIP. Aggregate has no exposed denominator/matched control; cross-project learning is not a KERNEL lane incident. |

The `coordination` domain classifier is not causal evidence. For example errors id7 (`cat -A` unsupported), id14 (search exit 2), and id1 (database open failure) do not establish agent misalignment. They were excluded from the comparison count. Verdict rows and phases are also not independent incidents; repeated reviews on one contract must not inflate a failure rate.

## Existing KERNEL controls and design tension

[adversary.md:49](../../agents/adversary.md#L49) already checks overlap, actual output bodies, scope drift, and duplicate diffs before code quality. [lane-worker.md:14](../../agents/lane-worker.md#L14) gives each worker an exact file slice; workers checkpoint, stop on collision, and leave integration to the orchestrator. Native transport would need to preserve that authority rather than replace contracts or AgentDB's durable evidence.

The repository currently contains a real policy tension: [git WIP:165](../../AGENTS.md#L165) says parallel file-disjoint branches and “never worktrees”; [I0.14:358](../../AGENTS.md#L358) permits worktrees only for genuinely colliding concurrent surgeons. Do not silently interpret either passage as general permission to add worktrees. For disjoint 2–4 lanes both reject worktree-per-agent defaults. Teams do not settle this policy or solve integration by themselves.

## External failure checks (Channel A)

These are public user reports, not reproduced facts about the installed version. They constrain the optimistic counterfactual; they are not extra KERNEL incidents.

| Report | Relevant evidence and implication |
|---|---|
| [claude-code #93668](https://github.com/anthropics/claude-code/issues/93668) | Reporter describes a read-only reviewer claiming implementation work in a five-role team. Claim exclusivity is distinct from role suitability. Explicit assignment remains necessary. |
| [#99111](https://github.com/anthropics/claude-code/issues/99111) | Timestamped report describes corrections arriving after eight calls/64–66 seconds on 2.1.283/288. A sent correction is not evidence the writer stopped before the conflicting edit. Closed duplicate status does not prove present behavior. |
| [#25135](https://github.com/anthropics/claude-code/issues/25135) | Historical 2.1.39 report describes an alias creating an unread orphan inbox. Require an acknowledgment or inspect the deliverable; do not substitute mailbox-write success for receipt. |
| [#100013](https://github.com/anthropics/claude-code/issues/100013) | 2.1.291 report describes four resumed workers writing to stale inbox bindings. Issue displays Done, but this research did not independently establish a current fix. Restart tests remain relevant to durable coordination claims. |
| [#80604](https://github.com/anthropics/claude-code/issues/80604) | Long-context telemetry report alleges cache rewrites on 3/44 deliveries. Its 500k+ context workload does not establish an expected cost multiplier for KERNEL's 2–4 lanes. |

## Requested articles and paper claims (Channel D)

All URLs were opened on 2026-12-14; publication date and reported tested version are distinct from retrieval date.

| Source | Verified identity/method | What it supports and does not support |
|---|---|---|
| [Alexop, From Tasks to Swarms URL](https://alexop.dev/posts/from-tasks-to-swarms-agent-teams-in-claude-code/) | Current title: *Claude Code Agent Teams: How Multiple Sessions Coordinate (2026)*; Alex Op, February 8, 2026. First-person five-Sonnet blog QA example, reportedly 146+ URLs/83 posts in about three minutes. | Concrete exploration example; no solo control, repeated runs, billed token totals, or independently established production result. Its historical API descriptions should not override current host documentation. |
| [Fastero article](https://fastero.com/blog/claude-agent-teams) | *Claude Code Agent Teams: How They Work, How to Turn Them On, and When They Waste Tokens (2026)*; Fastero Dev Team, November 12, 2026; reports checking 2.1.284 on Windows 11 using help/version and two noninteractive tool probes. | Availability investigation, not a production throughput/cost comparison. Its token/team-size advice mostly relays official guidance. |
| [arXiv 2610.32060v1](https://arxiv.org/html/2610.32060v1) | *Understanding Communication Failures in Multi-Agent LLM Systems*, Priya Pitre et al.; submitted October 23, 2026. 7,300 task instances; taxonomy from 3,211 incorrect multi-round trajectories across eight benchmarks, typically 3/5/7 agents. | Communication can preserve consensus errors and suppress correct minorities. **78.6%** describes consensus/recovery co-occurrence in selected failed trajectories, not specification-plus-misalignment prevalence. Failed-only sampling cannot estimate unconditional failure incidence. No native Claude Code evaluation. |
| [arXiv 2610.19342v2](https://arxiv.org/html/2610.19342v2) | *Why Do Agent Teams Fail Across Boundaries? A Failure Taxonomy for Agent-to-Agent Systems with Private States*, Sarath Shekkizhar et al.; submitted October 14, revised October 15, 2026. Over 2,500 runs, 488 scenarios, eight families, twenty failure modes. | Different principals/private states/containerized settings support explicit peer verification. Transfer to KERNEL's same-principal coding lanes is indirect; this is not MAST or a Claude Code economics benchmark. |
| [actual MAST v3](https://arxiv.org/html/2503.13657v3) | *Why Do Multi-Agent LLM Systems Fail?*, Mert Cemri et al.; March 17, 2025 submission, October 26, 2025 revision. 1,600+ annotated traces/seven frameworks; taxonomy developed from 150 traces. | The “November 2026 MAST, ~79% specification+misalignment” claim is **not verified**. The paper's held-out annotation κ=.79 is agreement, not a failure share. Do not substitute it for the alleged statistic. Benchmark taxonomy is useful framing, not measured benefit for KERNEL. |

These sources establish that communication can itself fail, and that peer agreement is not correctness. They do not establish how many KERNEL incidents a mailbox would prevent. The April cached research predates these October 2026 papers and contains much stronger “confirmed” claims than the accessible KERNEL incident evidence warrants; this document does not import those certainty labels.

## Token and complexity tradeoff at 2–4 lanes

The [official cost guide](https://code.claude.com/docs/en/costs) estimates approximately 7x ordinary-session tokens for teammates in plan mode. It does not specify team count or a controlled measurement method. This is not a measured 2-lane or 4-lane multiplier, a dollar forecast, or a KERNEL result. Neither requested article supplies a matched production comparison at those sizes.

Analytical model, **not measured token data**: let `n` mean worker lanes excluding the lead; `S_i` is duplicated worker setup/context, `W_i` useful work, `M` messaging/repeated context, and `R` repair/integration work. Total usage is `T_lead + Σ(S_i + W_i) + M + R`. A speedup only helps if reduced critical-path work exceeds coordination and integration time. Tokens and wall time are different outcomes.

| Worker lanes | Possible worker-to-worker pairs, n(n−1)/2 | Lead-to-worker pairs | Likely operational consequence (hypothesis) |
|---|---:|---:|---|
| 2 | 1 | 2 | Easiest place to test whether a real peer dependency benefits from direct exchange; otherwise the existing lead relay may suffice. |
| 3 | 3 | 3 | More simultaneous useful work, but more ownership boundaries and duplicated setup. Need evidence a third independent slice exists. |
| 4 | 6 | 4 | Six possible peer channels plus four lead relationships; avoid all-to-all progress chatter. Integration and shared metadata are still serialized. |

These counts describe possible relationships, not message counts or O(n²) measured token growth. Sparse dependency-directed messaging can remain small. Native task tools could replace some manual status polling; adding task state beside AgentDB without an authority rule could instead create another inconsistent status surface, resembling row 3. Model-mixed teams and cache behavior further prevent a universal token ratio.

Three approaches were considered: (1) retain current file-disjoint lanes, AgentDB and lead routing; (2) selectively use existing peer messaging only where a dependency requires it; (3) introduce native Teams/task-state integration. **Choose (1), allowing (2) within current authorization.** They require no production code. Approach (3) adds lifecycle/version/headless compatibility and dual-state reconciliation before an observed local benefit has been established. No source proves the absence of useful future cases; the current evidence simply does not justify broad adoption.

## Pre-flight checklist for any later evaluation

- [ ] Select a real recurring case of duplicated assignment or delayed dependency information; preserve its original trace and counterfactual, rather than relabeling a code defect as coordination.
- [ ] Pin host/version/runtime and prove real teammate creation, task availability, correction receipt, and completion behavior; current headless restrictions matter for automation.
- [ ] Keep exact file owners and one integration authority; define which task state is authoritative and how AgentDB receives durable evidence.
- [ ] Define rejection paths for wrong owner, duplicate semantic task, claimed-but-missing implementation, stale status, restart, and same-file collision. Inspect actual files and run decisive checks.
- [ ] Compare matched 2-, 3-, and 4-worker tasks against the current workflow. Capture total lead+worker input/output/cache tokens, elapsed time, accepted deliverables, integration time, defects, and rework; define budget and stop conditions before spending.
- [ ] Preserve verifier dissent and pin every verdict to SHA/artifact; neither a complete task nor an acknowledged message overrides a failed reproduction.

## Tearitapart verdict: REVISE

Reviewed: 2026-12-14. Scope: one research document; production proposal unimplemented. Research-only change is tier 1. Native coordination adoption would be durable tier 2+ work requiring a separate bounded contract.

Big 5 applied to the proposal rather than invented application code: **input validation: incomplete** (unverified headline statistic and unexposed H093 denominator); **edge cases: incomplete** (receipt, restart, ownership and headless behavior untested locally); **error handling: retain existing gates**; **duplication: risk** (task list plus AgentDB authority); **complexity: unproven return** (extra state/lifecycle against an already small lane count). Application auth/XSS/rate-limiting checks are not applicable to this document. No production behavior was tested.

**REVISE: narrow the hypothesis to observable assignment/relay failures and define a matched, budgeted evaluation before proposing native adoption.** The evidence does not support claiming messaging prevents false completion, scope drift, branch accumulation, or code/security defects. Preserve [adversary.md:49](../../agents/adversary.md#L49), [lane-worker.md:21](../../agents/lane-worker.md#L21), and the [WIP rule:165](../../AGENTS.md#L165). Resolve the WIP/I0.14 wording if implementation ever needs isolation; this research does not change it. No follow-up issue should be opened under the user's PROCEED-only condition.

## Notes and limits

Coverage is thin for independently evidenced local coordination incidents and controlled production comparisons at 2–4 workers. Channel A supplied historical issue reports; Channel D supplied two articles and primary papers, not a matched KERNEL production experiment. A supplementary forum sweep would not repair the missing local traces or controlled economics and was omitted rather than padding the case count. Eight comparison rows are not eight independent incidents (row 4 shares a sequence with row 3); provenance classes explicitly prevent that interpretation. The accessible snapshot cannot recover H093's calculation or establish universal causal prevention. Sources are time/version-specific; published issue closure and successful message writes were not treated as verified fixes or executed work.
