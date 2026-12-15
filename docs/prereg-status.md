# Preregistration status, issue #33

## Current source-frame amendment, 2026-12-15 UTC, issue #59

NOT FROZEN. The original candidate inventory, ranked pool, briefs and earlier
receipts are preserved. The full-context independent eligibility review covers
166 original candidates: 117 incompatible under the currently supplied safe
equivalence evidence, 46 requiring recovery, and three supported code-task
recoveries. Its conditional upper bound is 49, below the required 60 even if
all unresolved candidates recover. Source:
`benchmark/verification/task-59-independent-finalized-classifications.json`.
This does not prove that future safe live equivalence is impossible.

The dated rule and feasibility receipt are under `benchmark/tasks/eligibility-*`.
The unchanged seed is 20261212. Underfill produces no replacement pool. No
changed pool is certified and no agent arm, pilot, registration or publication
is authorized. Source objects resolve for every original candidate, but outcome
parents alone do not establish original starting states. The three code tasks
have independent old-fails/actual-outcome-passes receipts and brief-only corpora.

The required new population input is dispatched in
[issue #60](https://github.com/ariaxhan/fleet-mcp/issues/60), which owns an explicit
independently reviewed source-frame expansion or safe equivalence evidence.
Issue #59 resumes recovery and the deterministic redraw using that input;
issue #58 consumes #59 and is not its prerequisite. Issue #33 must retain the
full original audit history and require a complete independently reviewed
executable cohort before registration. A passing repository test suite does
not resolve the source-frame shortfall. The older status below remains history.


## Executable-input audit, 2026-12-15 UTC, issue #58

Status: NOT FROZEN. G2 and issues #28, #29, and #32 are complete. The
older observations below are retained as history, not current blockers.

The executable task audit is `benchmark/tasks/source-recovery.json`, generated
by `python3.12 benchmark/tasks/preflight.py --source-root
/Users/slowember/VaultsInternal/CodingVault --output
benchmark/tasks/source-recovery.json`. Its nonzero exit records incomplete
inputs. One task has a recovered pre-task commit and semantic oracle validated
against old and completed source states. The other 59 tasks are not executable.
All 60 shared brief hashes are checked; outcome commits and their parents are
recovery evidence, never independent correctness oracles by themselves.

The remaining recovery and pre-freeze eligibility work is dispatched in
[issue #59](https://github.com/ariaxhan/fleet-mcp/issues/59). It must preserve
the original pool and briefs, recover safe fixtures and independent oracles,
and obtain independent review of any deterministic eligibility amendment.
Live login, disk offload, personal voice publication, and device acceptance
cannot silently become code-only fixture tasks.

Issue #58 also supplies a pinned isolated-store harness configuration,
an immutable archive-ID mapping, executable statistical planning, and bounded
synthetic numerical validation. These inputs do not establish a ready task
pool or authorize registration. See
`benchmark/verification/issue-58-readiness.md` for commands, limitations, and
the fresh hash receipt. No benchmark arm or pilot was launched by this work;
no `bench-prereg-v1` tag was created. Issue #33 retains registration and remote
chronology ownership.

## Historical observation, 2026-11-23

Observed at 2026-11-23T01:12:11Z on main at `7d2744c`. Status: NOT FROZEN, gate prerequisites absent.
This is a readiness record, not a preregistration. No `bench-prereg-v1` tag was created.

## Evidence

- `PRD.md` is still v1 ("Draft for review"); G0 revision issues #2 to #10 are OPEN. The statistics contract (R5) that the preregistration must restate does not exist yet.
- G1 (#16) and G2 build issues (#17 to #27) are OPEN. No `src/`, `sidecar/`, or deployed server exists, so no server commit hash can be frozen.
- Task pool (#28), harness and capture (#29), and archive (#32) are OPEN. No ranked pool, seed, starting-state snapshots, or capture definitions exist to freeze.
- `git tag -l` and `git ls-remote --tags origin` return no `bench-prereg-v1`.
- No "with" run has occurred (see [pilot status](pilot-status.md), [confirmatory status](confirmatory-status.md)), so the ordering rule still holds.

## Acceptance disposition

| Issue acceptance | Disposition |
|---|---|
| prereg md and json committed, tagged, SHA-256 in tag | NOT DONE: freezing placeholders would register a protocol that cannot be run |
| Remote timestamped registration record | NOT DONE: nothing to register |
| Freeze predates first "with" run | HOLDS so far: zero "with" runs exist |
| PRD 8.6 contents present (model ID, pool and seed, analysis, verification plan) | NOT DONE: pool, server commit, revised 8.6 absent |

## Pre-freeze implementation selection (recorded 2026-12-13, resolves #29/#33 cycle, #52)

Model and CLI selection for #29 pinned-model token-capture confirmation. Not a freeze: status above stays NOT FROZEN, and no benchmark arm may run.

| Field | Value | Source |
|---|---|---|
| Codex model | `gpt-6.1-sol` | `~/.codex/config.toml` on Studio; pinned in `~/workspace/goals/fleet-mcp-unified-server/GOAL.md` (Nov 23) |
| Reasoning effort | `low` | `~/.codex/config.toml` on Studio |
| CLI | `codex-cli 0.163.0` | `codex --version` on Studio, live check 2026-12-13 (runner inbox 20261213T001851Z_dec5a3); GOAL.md cancellation decision records the same pair |

Commission (owning chat 28a23458, as relayed by the runner inbox; paraphrase, not a quote): Codex solo, most recent version, optimize a single model first.

## Resume condition

Freeze only after G2 passes and #28, #29, #32 land. Then write `benchmark/preregistration.md` and `.json` from revised PRD Section 8.6, commit, compute SHA-256 of both, create annotated tag `bench-prereg-v1` carrying the hashes, push the tag, and register a remote timestamped record (for example OSF or a public GitHub release plus an RFC 3161 timestamp) before any pilot arm runs.

Scope boundary: personal-project corpus only. No TBS data, repos, issues, or MCP content may be read, ingested, quoted, or served.

## Executable recovery of the amended safe set (#59, 2026-12-15 UTC)

53 of the 67 reviewed safe rows are executable (manifest, hashed fixtures, shared clean memory, oracle failing on start and passing on reference); 14 are dropped with recorded reasons; 7 short of the required 60, so no pool is drawn (`python3.12 benchmark/pool/redraw.py` refuses underfill). Details: `benchmark/tasks/recovery-2026-12-15.md`. NOT FROZEN; no arm, pilot or bench-prereg-v1 ran.
