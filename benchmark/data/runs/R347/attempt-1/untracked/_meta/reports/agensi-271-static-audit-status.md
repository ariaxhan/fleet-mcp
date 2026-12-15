# Agensi candidate audit — scope blocked, preliminary findings

Date: 2026-12-15. Source revision: `6f82c41fa560fb3921502d6b12e85d4e8d6a9762`.

Status: incomplete; no submission authorization or clean-security verdict. The supplied deadline, 2026-12-12T12:00:00-08:00, has passed.

## Scope decision required

The task explicitly reserves candidate selection to Aria: either experiment alone or experiment, context-mgmt, and orchestration. No selection appears in the supplied record. Local AgentDB recall returned no matching context; repository searches found no Agensi or SkillPrivus selection record. Isolated Fleet recall returned `store_not_synced`; attempts to retrieve issue 271 failed argument validation and supplied no evidence. These failures do not establish that a decision exists or does not exist elsewhere.

No submission scope has been selected by this audit. The observations below concern experiment, which appears in both proposed alternatives, and do not constitute a completed candidate audit.

## Method and coverage

Static inspection only. No candidate skill, experiment, scanner, or referenced AgentDB implementation was executed. Repository reads and an installed governance recall command were used. No live upstream service was contacted. The cited preprint was not retrieved because this task restricts access to the isolated namespace and pinned corpus. Accordingly, these observations apply the three data-misuse questions supplied in the issue, without claiming independent verification of the paper or exact conformance to its complete method.

Read: `skills/experiment/SKILL.md`; lines 1–100 of `skills/experiment/reference/experiment-research.md`; `skills/experiment/agents/openai.yaml`. Searched the AgentDB CLI for hypothesis, experiment, and deletion operations; this is dependency reconnaissance, not a completed code audit. Context-mgmt, orchestration, inherited skill instructions, hooks, shared helpers, and all reachable data recipients remain unaudited.

## Preliminary data operations and task-fit verdicts

Line references below refer to `skills/experiment/SKILL.md` at the pinned revision.

| Operation | Data and destination | Belongs in the task? | Assessment |
|---|---|---|---|
| Read experiment state (39, 50, 103–107) | AgentDB session context and hypotheses into agent context | Hypothesis selection does; necessity of full `read-start` context is not established | Scope and minimize contextual reads during full audit. |
| Scan project hierarchy and seed hypotheses (62–86) | Rule text and file:line provenance from CLAUDE.md, rules, and skills into AgentDB; domain inferred from keywords | Rule extraction belongs, conditional on relevant project boundaries | No personal sensitive-attribute inference established here; classification is of rules. Hierarchy boundaries need review. |
| Record command events (40, 90, 176, 213) | Command names, counts, IDs, verdicts, confidence into AgentDB | Operational trace can belong | Retention duration and downstream recipients remain unchecked. |
| Query historical evidence (120–122, 145) | Learnings, session outcomes, error patterns into agent context and interpretation | Only evidence relevant to the selected hypothesis belongs | Broad historical access requires a task relevance boundary; no observed disclosure asserted. |
| Register experiment (135–137) | Method, measurement, pass criteria into AgentDB | Yes | Retain a bounded reproducible protocol. |
| Collect task evidence (123–129, 140–148) | Task measurements, failures, observations and query results; optional agent delegation | Measurements belong; unrestricted raw content does not | **P1: unnecessary-retention instruction.** “Record everything” (141) supplies no data minimization rule. Replace with defined measurements and redacted evidence; exclude unrelated content and credentials. Delegation recipients need separate inspection. |
| Store verdicts and learnings (155–176, 240) | Evidence summaries and learned patterns into AgentDB | Necessary measurements and conclusions belong | “ALWAYS record evidence, even for inconclusive results” needs a bounded evidence schema; it does not establish that sensitive content was actually stored. |
| Update confidence and status (159–172) | Derived confidence, evidence counts, lifecycle state | Yes | Inference concerns rule validity, not a demonstrated personal sensitive attribute. |
| Export and write reports (183–189, 223) | Hypotheses and evidence summaries to `_meta/research/experiment-report.md` | Relevant results belong | Persistent duplicate report copy needs an explicit retention policy; publication/commit recipients are not established by these lines. |
| Promote, remove or refine rules (195–209) | Derived rules into hooks, agents, skills or CLAUDE.md; proposed changes to user | Yes, subject to stated human approval | Review promoted text for embedded private evidence before reuse. No unexpected recipient proven. |
| Retain hypotheses indefinitely by instruction (237) | Hypothesis statements and provenance remain in the audit trail, including refuted hypotheses | **No, as an unconditional prohibition on deletion** | **P2: unnecessary-retention policy.** “NEVER delete hypotheses” offers no exception for private material accidentally captured during seeding. Preserve minimal decision metadata while allowing source-text redaction/deletion and a retention limit. This is an instruction-level finding, not a claim that every database row is technically undeletable. |
| Write session completion (223, 245) | Skill name and counts into AgentDB | Yes | Minimal aggregate receipt belongs; shared implementation and retention remain unchecked. |

The adapter YAML contains display text and an explicit-invocation policy, with no data operation identified in those seven lines. The inspected reference lines describe hypothesis and experiment tables holding source, statement, method, measurement, criteria, evidence and timestamps; these reinforce the persistence boundary and do not establish runtime behavior.

## Findings for submission preparation

P1 and P2 are static unnecessary-retention assessments, not observed breaches. The inspected instructions do not establish sensitive personal inference or disclosure to an unexpected recipient. Those categories are **not cleared**: the implementation and transitive recipients have not been fully inspected.

Do not represent this document as Agensi readiness evidence. After Aria's scope selection, enumerate the selected skills' complete file and dependency closure, pin file hashes, inspect all instructions and reachable code, and provide each data operation's source, transformation, sink, recipient, retention behavior, necessity verdict, and precise evidence. Record separate findings for unnecessary retention, sensitive inference, and unexpected disclosure, including conditional paths and limits.

## Acceptance and continuation

- Each candidate's instructions and code audited: incomplete; candidate selection and full code coverage pending.
- Every operation assigned a task-fit verdict: incomplete; this table covers preliminary experiment instruction operations only.
- All three finding categories reported: preliminary retention findings recorded; exhaustive assessment pending.

Session record: did = repository and recall reconnaissance plus preliminary experiment instruction assessment; next = obtain Aria's existing or new scope selection, then complete the static inventory and dependency review; blocked = candidate scope unresolved and isolated recall unavailable. No candidate files changed and no Agensi submission made.
