# Independent review record for bench-prereg-v2 (fleet-mcp#62)

Reviewers were separate agent sessions with no shared context with the producer. Each was given the diff and the goal, not the producer's conclusions, was read-only, and launched no model call or benchmark arm. Review ran on the harness diff before this freeze; the freeze commit adds only the generated amendment files, the timestamp records and this file.

## Round 1: CHANGES REQUIRED (3 blockers, fixed)

- Terminal record not written for failures before the agent launch: the try/finally now starts at worktree creation; test EarlyFailure and SurfaceGateInRun.
- Loopback check accepted `http://127.0.0.1:1@evil/...`: URL is parsed (scheme, hostname, no userinfo, port), must equal the started Worker URL, bearer env var pinned, header overrides rejected; tests added.
- `codex mcp list` cannot see app connectors: stated as a limit in the amendment; control canary in the proof file; per-run stderr scan recorded in every record.json. Not claimed as a proof of absence.
- Should-fix items also fixed: nested cleanup and SIGTERM handler, auth rotation write-back, argv overflow (pathspec from stdin), return-code checks, nested repos and per-file errors, verifier process group, prelaunch-aborted records skipped by score.py, duplicate or malformed enabled_tools.

## Round 2: CHANGES REQUIRED (1 blocker, fixed)

- RLIMIT_FSIZE broke legitimate verifier writes: replaced by a watcher that caps captured stdout and stderr only (tests added).
- Fixed: missing credential source fails closed and leaves no home; agent spawn failure stays prelaunch; absent surface_policy refuses launch; GIT_LITERAL_PATHSPECS; SIGTERM ignored during the final record and cleanup; guarded price and binary-identity reads; amendment claims without evidence removed or reworded (contrast canary, archive, SD rule stated as new, tag-guard scope, loopback wording).

## Round 3 (delta): CHANGES REQUIRED, remaining items fixed or accepted

- Fixed: the review file did not exist (this file); record construction wrapped with a minimal fallback record; tests added for missing surface_policy, spawn failure, glob-named untracked files.
- Date: the amendment is dated in UTC (2026-12-15 UTC at freeze); the reviewer compared with the local Pacific date.
- Accepted residuals, disclosed: SIGTERM ignored during cleanup is inherited by git children; a SIGTERM in the instant between make_codex_home returning and its assignment could leak the credential copy; a SIGTERM during the agent run kills the agent process, not necessarily its grandchildren; the tool list is proven as the exact CLI override, not from the server.

No fourth round was run. The final verdict is therefore not an unqualified APPROVE: the third reviewer's blockers were fixed by the producer and the full suite (66 tests) passes, but the fixes themselves were not re-reviewed. The #37 verifier session should re-review them.
