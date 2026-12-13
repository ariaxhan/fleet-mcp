# Issue Context full build, issue 21

Goal: durable fresh issue and PR snapshots, webhook and sweep repair, retry-safe comments.
Constraints: personal fleet-mcp only, shared core landed, G0 and G1 GO, no benchmark or publication.
Inputs: allowlisted GitHub API and signed events; authenticated scoped callers.
Outputs: issue and PR reads, feed and resources, comment write receipts in D1.
Done when: repository tests and types pass; real personal API data exercises the read paths.

Choice: extend the existing D1 snapshot path and shared feed, no KV snapshot path.
Rejected: a second issue store duplicates authority; forwarding all reads loses durable versions.
Owned integration paths: src/issues.ts, src/handler.ts, src/mcp.ts, src/index.ts,
tests/issue-context.test.ts, scripts/issue-context-proof.ts, docs/issues/acceptance.md.
Delegated paths: src/issue-writes.ts, src/pulls.ts, tests for those modules, migrations 0015 and 0016.
Shadow comparison ineligible: existing read-path tests cover implemented reads and pass;
no existing failing isolated test covers missing comment or PR exports before editing.
Previous artifact directory 751-1795399377 is absent in this lane; no checkpoint is available.
Current source and Fleet #17 closed receipt supersede the old G1 blocker.
