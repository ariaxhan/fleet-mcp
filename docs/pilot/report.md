# Pilot: CLI-only vs Fleet MCP tool-call density (fleet-mcp#55, #56)

## Protocol violation disposition, 2026-12-12

EXCLUDED, UNPROVEN, NOT ACCEPTANCE EVIDENCE. The previous attempt executed these
runs without `bench-prereg-v1`. This violates AGENTS.md's explicit requirement
that the freeze precede every "with" run, pilot included. The historical report
below and raw transcripts are retained for audit, not independently verified
experimental findings. Its statement that #33 is not involved is superseded by
this disposition. These runs cannot retroactively satisfy preregistration or
the paired-measurement acceptance item. No replacement run was started.

The old driver is disabled. Resume only after ariaxhan/fleet-mcp#33 provides the
frozen protocol, exact model, cache conditions, capture contract, and timestamped
registration. Use its authorized harness and obtain independent verification
before publishing results. This note does not freeze or amend that protocol.

## Historical report, retained verbatim

Status: PILOT, UNPROVEN. n=1 run per cell, one model (claude-sonnet-5-5), three tasks, no confidence intervals, not preregistered (bench-prereg-v1 / #33 is not involved and is unchanged). It shows what happened in these six runs, nothing more. Run 2026-12-12 08:15 to 08:23 PT on Studio via claude-token headless.

## Method
Each task: read one fleet-mcp issue (title, body, latest comments) and recall relevant lessons, then summarize. Tasks: #33 (preregistration), #55 (deploy/CI), #20 (recall).
- CLI arm: `mcp__fleet__*` denied; told to use `gh issue view` and `agentdb recall`.
- MCP arm: `Bash(gh)` and `Bash(agentdb)` denied; told to use `mcp__fleet__issue_get` and `mcp__fleet__recall_query`.
Driver `scripts/pilot-measure.sh`, analysis `scripts/pilot-analyze.py`, per-run table `docs/pilot/summary.json`, raw stream-json transcripts `docs/pilot/raw/`. All figures below are computed from the `result` record and `tool_use` blocks of those transcripts.

## Results (sum over the 3 tasks)
| arm | tool calls | turns | output tokens | total input tokens (input + cache read + cache create) | cost USD |
|---|---|---|---|---|---|
| CLI-only | 4 (4 Bash) | 7 | 2667 | 308118 | 0.4375 |
| Fleet MCP | 9 (3 ToolSearch, 3 issue_get, 3 recall_query) | 12 | 2691 | 411387 | 0.5229 |

Per task calls (CLI / MCP): #33 1 / 3, #55 2 / 3, #20 1 / 3. Wall time was about 69 to 73 s in every run. No tool errors in any run; all six answers were non-empty and on topic (answer lengths 1365 to 1761 chars, not graded for quality).

## What this says
- In this pilot Fleet MCP did NOT reduce tool calls or tokens: it used more calls (9 vs 4), more turns, and about 33% more input tokens and 20% more cost.
- Why, from the transcripts: MCP tools are deferred in Claude Code, so each MCP run spent one extra ToolSearch call to load the schemas before the two real calls; the CLI arm fetched the issue and ran recall in a single compound Bash call. The MCP arm needs two calls where a shell can batch both.
- Output tokens are equal within 1%.
- Not measured: issue_list (the live deploy of the fix was not yet running), cross-source tasks where one MCP call replaces many gh calls, answer quality, repeated runs.
- To prove or refute: preregistered task pool, at least 20 runs per arm, same model and cache condition, quality grading by an independent party (the #33 benchmark).

## Related changes in the same commit
- issue_list fix: the full reconcile observed 56 issues sequentially (about 2 to 3 GitHub calls each) inside a 15 s deadline. Now bounded parallelism 8, list objects reused (no per-issue refetch), incremental reconcile after the first, 28 s deadline. Regression test: 60 issues, 1 list call, 0 per-issue calls.
- Recall freshness: `scripts/sync-recall-cron.sh` plus launchd `com.aria.fleet-mcp-recall-sync` (every 240 s, under the 300 s default); `sync-recall.py` now allows https://mcp.ariaxhan.com.
