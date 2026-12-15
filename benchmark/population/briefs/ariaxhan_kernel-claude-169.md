hooks/scripts/github-integration.sh (341 lines) is alive and session summaries still post via session-end.sh, but _gh_post_learning / _gh_post_decision / _gh_post_handoff have ZERO callers (verified), and issue-per-contract eroded when the commands layer died (c23e6cb). Nothing was ever decided-removed; it bled out through rewrites.

Scope:
- Reconnect the three orphaned posting functions at their natural call sites (retrospective, handoff, agentdb learn flows).
- Restore issue-per-commission: tier-2+ contracts open a GitHub Issue; PRs reference it; verdicts land as comments.
- All profile-gated as today; fire-and-forget, never block on GitHub.