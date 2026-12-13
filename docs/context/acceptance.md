# Exemplar and Brief acceptance

Issue: ariaxhan/fleet-mcp#19. Functional acceptance only, not a benchmark result.

The implementation extends the full shared core from #17, commit
293090578dfa0ac0bf54b878232336edd30eb272. G0 and the current G1 review 2 record GO.
This recovery read the previous attempt log and implementation contract. Commit
67149a7 failed trusted publication because newer Fleet Status changes overlapped
core, handler and MCP paths. The recovered implementation is reconciled with
4118d3f, preserving Fleet Status notifications, routes and resources.
The old shared-core dependency is resolved according to the authenticated Fleet issue read.

## Surfaces

References use one store, registry, delta engine and recoverable outbox for `doc` and
`exemplar` kinds. Public `ref_publish` and `/admin/ref/publish` use that implementation.
Admin calls additionally require `admin`. `/admin/ref/retire` appends a tombstone.
The existing document endpoints continue using the same full core. Canonical document
reads accept `path` or `name`. MCP resources support `doc://name#version` and
`exemplar://name#version`. Reference lists and explicit diffs check source visibility.
JSON diffs include field changes alongside the lossless shared text delta.

Brief operations use `brief:write`, `brief:read` and `brief:record` separately.
Bodies use shared content-addressed blobs, immutable `versions`, and `change_events`.
`brief_heads` holds the current pointer. `brief_runs` appends a separate sequence pinned
to the executed body version. A recorded run changes neither the body hash nor version.
`brief://id#version` and `run://id/n` resolve through the protected HTTP handlers.
`handoff_get_run_history(brief_id)` reads the Brief history. Brief deltas apply to
`body_text` in the advertised canonical JSON encoding, reconstructing the exact hash.
Authored briefs explicitly identify authored provenance rather than claiming a Git source.

## Personal corpus

`corpus/seed-manifest.json` pins a personal document, named exemplar and structured
brief to immutable source commits and SHA-256 values. The conservative seed is this
repository's rules and task #19 from its execution plan. This is a concrete operational
seed selection, not a claim that preregistration has already frozen it. #33 later freezes
the manifest and returned version hashes together under `bench-prereg-v1`.

The executor validates every source repository before opening any source file, reads
only the enumerated immutable Git blobs, verifies hashes, and uses stable retry keys.
Run `node scripts/corpus-seed.mjs corpus/seed-manifest.json checkout-map.json` to inspect
the seed; append an HTTPS origin and receipt path with `FLEET_SEED_TOKEN` to ingest it.
The checkout map contains explicit permitted repository paths, never directory scans.
See ../corpus-seeding.md for the full invocation.

## Verification and limits

Reproduce the local surface receipt:

```sh
npx tsx scripts/context-proof.ts docs/context/evidence/local-surface.json
npm test
npm run typecheck
npm run build
```

The receipt in `evidence/local-surface.json` records actual authenticated Worker-handler
calls against SQLite and content-addressed storage using the committed personal source
bytes. It captures seed results, retry deduplication, admin publish, exact Exemplar and
Brief delta reconstruction, a revision, and run history pinned to the earlier body.
`tests/context-mcp.test.ts` additionally exercises the MCP transport, version fragments,
capability discovery, admin grants, retirement, canonical paths and event visibility.
`tests/brief.test.ts` covers races, revoked source access, bad versions and corrupted blobs.
`tests/corpus-seed.test.ts` verifies real personal seeding and synthetic excluded-source refusal.

Test, typecheck and dry-build output is retained in `evidence/` with trailing
whitespace removed. The first full test
run had one timing-sensitive existing Render deadline assertion failure; it is preserved
as `tests-first-run.log`. No Render code or assertions were changed. The isolated rerun reproduced that Render failure; the subsequent full suite passed
all tests. Both outputs are separate receipts, not replacements for either failure.

The original build had no existing isolated failing acceptance command. During
recovery, a failing seeded-provenance regression made the timestamp fix eligible
for a copied-tree local shadow. The enqueue failed because the confined runner home resolved inside the source
tree, causing recursive snapshot copying (shutil.Error, file name too long).
The incomplete snapshot was removed. No model result exists or was applied.

This lane does not push or deploy. Remote deployment, migration 0018, production seeding,
and default-branch surface verification belong to the trusted runner after this commit
is landed. The local receipt is not evidence that the deployed service already runs this
revision. No preregistration freeze, benchmark arm, or result publication was performed.

## Read-boundary incident

An initial broad text search under `docs/` returned historical mixed-corpus baseline
snippets in its output. Subsequent inspection used enumerated personal implementation,
contract and seed paths. No historical snippet was ingested into resources, used as seed
material or used for measurement. This attempt does not claim clean read-boundary
certification; the local personal corpus receipts certify only the enumerated seeded bytes.

## Recovery verification

The current production `/version` read returned commit
4118d3fc7f5d28c21ec12340eb179a2426ddb43b on 2026-12-13 UTC.
This confirms the prior implementation was never deployed, so no production seed
or revision effects were repeated. The recovered surface proof is retained in
`evidence/recovery-surface.json`. The recovery full suite passed 136 tests plus forward migration validation
(source: `evidence/recovery-tests.log`); typecheck and dry build also passed.
Test and build outputs for this recovery are retained separately from the original attempt evidence.

Independent code review identified source observation timestamps being reset on
Brief revisions. Creation now validates and clamps the timestamp, and revisions
preserve it with the pinned source provenance. The regression failed before the
fix, expected 2026-11-01 but returned the current time; it passes after the fix.
This is code review plus local verification, not an independent production receipt.

Authenticated issue #33 inspection confirms its freeze depends on #19. Therefore
the operational seed list is committed before G2, and the same manifest plus
returned resource hashes are inputs to the later freeze. Freezing now would
violate #33 ordering. No experimental run was made.
