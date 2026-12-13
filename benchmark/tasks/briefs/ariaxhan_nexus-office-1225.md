# Runner: pre-flight auth check before dispatch — OAuth kills burn up to 4h per attempt

## Summary

In the Nov 15–22 window, 3 attempts died with "Failed to authenticate: OAuth session expired / token revoked" (4.2h total). One of them, attempt #938 (nexus-office#1185), ran 231 minutes before the auth failure surfaced — the agent worked nearly 4 hours, then failed to authenticate at the end. (The fleet-mcp baseline report's "10 auth-killed attempts" overcounts: the broader auth-keyword matches are mostly blocker waits — Apple ID unavailable, HeyGen OAuth rail offline, Vercel 403s — not kills. Exact OAuth kills: 3.)

A session that is dead at dispatch should fail in minute 1, not hour 4. There is already a `claude -p` canary in runner/loop.py (CANARY_TIMEOUT_S=60); verify whether it runs before each attempt dispatch on that account, and wire it in if it does not.

## Fix

1. Verify the existing canary runs before every attempt dispatch per account; if it only runs at startup or on failure, move it to pre-dispatch.
2. Prompt (runner/agent.py): the worker verifies its auth works in the first minute (a trivial authenticated call) and ends the attempt immediately as `machine` if auth is dead, instead of working for hours and failing at the end.

## Acceptance

- [ ] An account with a dead OAuth session fails its pre-dispatch check and the attempt is not started (or ends within minutes, not hours)
- [ ] The prompt tells the worker to verify auth in the first minute
- [ ] No OAuth-killed attempt in the following 7 days runs longer than 15 minutes

