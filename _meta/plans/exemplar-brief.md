# Exemplar and Brief implementation contract

Goal: implement #19 using the landed shared core, never a second version/delta stack.
Constraints: personal sources only, G0 and current G1 GO, no benchmark runs or freeze,
no push or deployment in this lane. Body versions and append-only run records are separate.
Inputs: immutable personal source provenance, validated brief fields, caller capabilities,
base versions and caller-scoped idempotency keys.
Outputs: protected HTTP and MCP tools/resources, version deltas, separate run history,
and a deterministic seed executor.
Done when: repository tests/typecheck pass, real personal source bytes round-trip through
the Worker handler, and runner verifies the landed surface. The seed manifest and resulting version hashes are inputs to the later #33 freeze,
not a prerequisite for operational seeding. No preregistered benchmark corpus claim is made.

Chosen approach: extend core doc operations with a resource kind, reuse versions, blobs,
change_events and computeDelta for Brief, with a separate brief head and run tables.
Rejected: a separate Exemplar store duplicates shared core safety machinery.
Rejected: recording runs as body versions invalidates immutable body reads.

Local shadow eligibility: no existing failing isolated acceptance command covers these
missing operations before edits. Existing tests cover the working doc core; new tests
are required. No copied-tree trial is enqueued without that required failing test.

Prior evidence: the supplied previous attempt directory and agent.log are absent in
this lane (ENOENT). No task checkpoint exists at that supplied location. Fleet issue_get
#17 now reports closed with runner-verified commit 293090578dfa0ac0bf54b878232336edd30eb272.
G0 signoff and G1 review 2 both record GO in the current checkout.


Recovery: prior implementation 67149a7 was accessible in this attempt. Its three
shared-file conflicts with 4118d3f are resolved while preserving Fleet Status.
The current receipt is docs/context/evidence/recovery-surface.json; original
receipts remain historical. The timestamp regression is tested before and after.
No benchmark, freeze, publication, push or deployment occurred in this lane.
