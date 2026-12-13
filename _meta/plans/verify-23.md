# Verify full build, issue 23

Goal: pure byte checks, complete Studio suite identities, immutable deployment status,
and fresh live gating with adversarial stale-green rejection.

Constraints: personal fleet-mcp corpus only, no publication or deployment in this lane.
G0 and G1 GO are recorded. Fleet issue_get observed #17 closed with verified main
commit 293090578dfa0ac0bf54b878232336edd30eb272 on 2026-12-12.

Inputs: supplied UTF-8 bytes, registered Studio suite receipts, explicitly granted
provider deployment IDs and live URLs. Outputs: immutable result records, complete
identities, original observation times, distinct forced runs and explicit misses.

Approach: reuse shared computed_results for pure checks and live probes; retain
Studio receipt provenance in verification_runs. Remove spike-only public behavior.
Reject building a second cache/store or executing arbitrary workspace commands.

Done when: tests cover byte and dependency changes, forced reruns, failed rerun
ordering, namespace isolation, offline observations, deployment mismatch and live
content changes. Protected HTTP and MCP dispatch exercise the implementation.
Runner owns main publication and subsequent deployed-surface verification.

Prior attempt reconciliation: supplied log reports no changed files. Its absolute
artifact directory is unavailable in this confined checkout; no checkpoint found.
Current main contains core #17 and the original suite-only Verify slice.

Recovery on 2026-12-13 UTC: implementation commit ddf5953 survived, but trusted
publication conflicted with newer Handoff and Issue Context registration. Reapplied
its changes to c8b9269, retaining all newer routes and resource templates. Renamed
the new Verify migration to 0018 to follow current main. Rechecked production
version without publishing. Refreshed local workerd receipts rather than claiming
the recovered implementation is deployed. Review found ignored TypeScript inputs
missing from the suite identity; a failing isolated regression and pre-edit shadow
snapshot precede the guarded compiler-input fix.

Final recovery validation: `npm test` passes all 129 tests and forward migrations
(`/tmp/fleet-23-final-tests.log`); typecheck passes (`/tmp/fleet-23-final-types.log`)
and dry-run build passes (`/tmp/fleet-23-final-build.log`). Both committed local
workerd receipts were captured during this attempt. The signed Studio receipt
uses the final compiler-input and extensionless-launcher fingerprints. The latter
regression first failed, then passed with complete installed dependency hashing.
The optional shadow has only request.json and its snapshot, no model receipts to
grade. The snapshot is 94 MB per `du -sh`, below the collection limit. No push,
deployment, benchmark arm, freeze or issue write occurred in this attempt.

Second recovery, 2026-12-13 UTC: replayed 6aa805b onto main 4118d3f.
The publication conflict was confined to src/mcp.ts: retained Fleet string-array
validation and flight/job resources while adding Verify union identity inputs and
resources. Exposed force/gating on verify_get and added a combined discovery and
forced-read regression. Current production /version reported 4118d3f, so recovered
receipts do not establish deployment. Runner retains publication and deployment
verification ownership. No new isolated failing implementation test exists for
this replay, so no new copied-tree local trial is eligible. Prior shadow outputs
are absent in this attempt, left ungraded. Read-only review found no acceptance
blocking defect. Fresh validation logs: /tmp/fleet-23-recovery-tests.log (144 pass),
/tmp/fleet-23-recovery-build.log (dry-run), and local migrations log.
Fresh signed capture passed on 2026-12-13 UTC. Intermediate failures were explicit:
checkout-local test fixtures caused invalid_workspace_input; concurrent npm cache
writes caused workspace_changed_during_suite; a long suite outlived the synthetic
heartbeat and returned connector_offline. Moved generated files and cache to /tmp,
serialized capture, and refreshed connector liveness through signed ingestion
without rewriting suite observation time. The local harness uses an explicit
3,600-second observation threshold and saves the raw suite before ingestion.
Final receipts now replace the recovered receipts with this attempt's captures.
Product freshness defaults are unchanged. Final 144-test and typecheck logs are
/tmp/fleet-23-recovery-final-tests.log and /tmp/fleet-23-recovery-final-types.log.

Third recovery, 2026-12-13 UTC: previous attempt's 4bd4ade was preserved but
publication conflicted after Exemplar and Brief landed in 88a1bd4. Replayed the
owned Verify paths onto that main. Resolved only MCP argument validation and
resource discovery, retaining typed object arrays and every newer resource while
adding union Verify identities. Expanded the negotiated surface regression to
assert Exemplar, Brief, Fleet and Verify discovery together. No new isolated
failing credential-free implementation acceptance test precedes this merge-only
recovery, so local shadow collection is ineligible. Prior model receipts are not
available in this attempt and remain ungraded. Production /version returned
2ac29132e0ef9e45f4d67e1f96f6919eb9e03b99 during this attempt; publication and
deployed verification remain assigned to the trusted runner. Fresh checkout had
no installed tool binaries, so initial test/typecheck could not start; npm ci
restores the documented toolchain before validation. No production effects repeated.

Third recovery terminal checks: 159 tests pass with
`TMPDIR=/tmp NODE_DISABLE_COMPILE_CACHE=1 NPM_CONFIG_CACHE=/tmp/fleet-23-third-cache node_modules/.bin/tsx --test --test-concurrency=1 tests/*.test.ts`
(`/tmp/fleet-23-third-serial-tests.log`). The default parallel npm test and one
isolated Render retry preserved failures at its 60 ms synthetic cleanup deadline
(`/tmp/fleet-23-third-tests.log`, `/tmp/fleet-23-third-render-retry.log`); serial
execution passes that unchanged test. `npm run typecheck` and `npm run build`
pass (`/tmp/fleet-23-third-types.log`, `/tmp/fleet-23-third-build.log`). Python
forward migrations pass. Local migration resumed successfully after renaming
Verify to 0019, because 0018 is now Brief-owned; the first migration command
had already read the old filename before rename and failed explicitly on that
missing file. Resume log: `/tmp/fleet-23-third-migrate-resume.log`.
Fresh signed Studio and pure workerd captures replaced both committed evidence
receipts after the serial suite completed. All asserted surface checks passed
(`/tmp/fleet-23-third-surface.log`, `/tmp/fleet-23-third-workerd.json`). The
previous shadow queue contains request.json and tree only, no model result to
grade. No push, deployment, benchmark arm or issue write occurred.
