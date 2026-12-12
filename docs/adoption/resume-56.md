# Fleet adoption status, 2026-12-12 (supersedes the earlier checkpoint)

Owner decision (fleet-mcp#56): #33 does not gate the pilot; pilot report stays labeled UNPROVEN. The earlier quarantine of docs/pilot/report.md and scripts/pilot-measure.sh is reverted.

Live checks this attempt (production /version commit 65685233, deployed):
- issue_list(ariaxhan/fleet-mcp, open) via mcp__fleet__issue_list returned results (no deadline_exceeded; payload ~393 KB).
- recall_query without allow_stale returned 8 lessons, source_observed_at 23:26:51Z, served 23:29:22Z (about 2.5 min fresh, scheduled sync every 240 s).
- This lane used mcp__fleet__issue_list and mcp__fleet__recall_query directly (lane brief live in nexus-office fc21c1ae).
- Pilot report: docs/pilot/report.md (n=1 per cell, UNPROVEN), raw transcripts in docs/pilot/raw.
