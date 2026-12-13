# Deterministic replays R1-R7 (PRD Section 8.3)

Run all: `benchmark/replays/run_all.sh` (python3, stdlib only; about 90 s). Results: `benchmark/replays/results/R*.json`. Output is deterministic (two consecutive runs produced identical files).

| Replay | Script | Area |
|---|---|---|
| R1 | r1_exemplar.py | Exemplar |
| R2 | r2_issue_context.py | Issue Context |
| R3 | r3_verify.py | Verify |
| R4 | r4_fleet_status.py | Fleet Status |
| R5 | r5_handoff.py | Handoff |
| R6 | r6_brief.py | Brief |
| R7 | r7_recall.py | Recall |

## Labels (binding)

Every result is a MECHANISM UPPER BOUND, not a measured saving and not proof of avoidability. Counts only (calls, bytes, invocations); no wall-clock. The agent experiment alone can show agents get faster or cheaper.

## Scope (Section 0)

Inputs are rebuilt from personal-project transcripts (Codex rollouts and Claude project transcripts). A session is in scope only if its cwd is under fleet-mcp, kernel-claude, llm-bench, model-familiarity-engine or runner-sdk AND its raw text has no excluded-domain marker. Unknown cwd is excluded. Excluded content is only counted, never stored or quoted. Each result's `scope` block records the counts (considered, excluded, in scope), per-session hashes, and one input hash. The original baseline sets (for example the 134 Antigravity prompts) are not in scope-verifiable form here, so the baseline counts in the PRD are not reproduced; these replays measure the same waste classes on the in-scope set, so numbers differ from the PRD baseline by design.

## Accounting

With-side totals count reference or call bytes, tool output bytes and schema overhead (the spike 10-tool set: 20793 minus 19719 = 1074 input tokens, 4770 schema bytes, recomputed from docs/spike/evidence). Schema tokens are charged once per session that would use the server. R1 shows the consequence: the schema overhead exceeds the upper-bound saving on this set (`net_input_tokens_upper_bound` is negative).

## Changed-file check

Transcripts carry no file hashes. R2 and R5 compare tool-output hashes between repeats; R3 uses a write-between proxy; a changed re-read or re-run counts as necessary, not waste. Hash-exact checking is UNPROVEN until the server's content hashes exist (G2).

## UNPROVEN

Handoff kill-and-resume re-done work, Brief prior-error repetition, dead-credential launches, and full-v1 schema overhead (handoff, brief, verify, render tools are not in the spike set) cannot be established without the built server or the agent experiment (G2 open).
