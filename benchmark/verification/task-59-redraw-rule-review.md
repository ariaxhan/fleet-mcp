# Independent redraw-rule review for task 59

Date: 2026-12-15 UTC. Verdict: suitable for conservative feasibility screening, pending completion of candidate classification corrections and independent review of any final replacement pool. This review does not certify a complete executable cohort or authorize registration.

I independently inspected `benchmark/pool/eligibility.py`, the rule JSON, the unchanged draw implementation and eligibility regression tests. The mechanism checks every original candidate exactly once against frozen inventory, pool and classification hashes. It verifies exact brief hashes and refuses unknown classification states. An incompatible classification cannot qualify. A recovery-required classification can qualify only with complete preflight and a pinned independent replay receipt, which is appropriate when later source evidence resolves an earlier missing-recovery finding.

The prior binding defect is repaired in the inspected configuration. Each currently listed recovery pins its manifest and verifier bytes in `reviewed_files`. Manifest hashes bind fixture, memory and corpus hashes; preflight rechecks their actual trees and immutable source resolution. Independent replay must identify the same task, affirm source-byte verification, fail at the manifest start commit and pass at the full completed commit in the original candidate record. Changing a receipt's old revision to another commit no longer qualifies that candidate. This is a substantive safeguard against unrelated old-fails/new-passes evidence.

I ran `python3 -m unittest discover -s benchmark/tasks -p test_eligibility.py`; all four tests passed. They independently reproduce the original draw bytes, check full original candidate accounting and deterministic underfill refusal, reject reviewed-manifest drift, and reject changed or duplicate classification coverage. I also independently copied the relevant benchmark directories into a temporary tree and tested two additional mutations. A changed old revision, even after updating its receipt hash, removed replay support and eligibility. A changed verifier byte raised `reviewed recovery file changed`. These checks ran no benchmark agent, publication, pool replacement or registration.

The draw retains the original seed and allocation implementation and does not inspect benchmark arm effects. Fewer qualified candidates than the required cohort size produce no replacement pool. A future sufficiently populated output remains explicitly a preview requiring independent pool review. The original pool stays preserved. The full classification correction is underway, so its final hash must be updated deliberately in the rule before final feasibility regeneration. No final changed pool has been produced or certified by this review.

No remaining substantive defect was found in the inspected current rule configuration. Configuration review remains necessary: `reviewed_files` is a declared mapping, so future added recoveries must actually list their exact manifest and every verifier dependency. The present entries list their manifest and single-file verifier. The eventual preregistration must freeze the exact rule, draw code, receipts, manifests and source trees together; a seed alone does not freeze implementation semantics. Documentation-oracle truth and live-state equivalence still require independent semantic review, and are not inferred from a ready preflight row.

Inspected source hashes, recorded before further classification edits:

- `benchmark/pool/eligibility.py`: `75ab0c8c71660dab8cd43e9bde308aa315ae1e7ce05479019a8c9ac1d7536d91`
- `benchmark/pool/draw.py`: `a97341651035632c55a6e7d0e506c03b1a2b1da7e3e995403d6ef6a47fda29c7`
- `benchmark/tasks/eligibility-rule-v1.json`: `a8af7a446c83dafaecf431ef29be73aabcba3740af4332d0290854d28bf1c8e6`

## Final configuration review after context corrections and fixture integration

Final verdict: suitable for the current conservative feasibility decision. Classification corrections are complete and pinned. A complete changed pool remains unavailable, so this does not certify a replacement cohort or authorize registration.

I independently re-inspected the final rule and full-candidate mechanism after the finalized classification review and docs fixture-overlay repair. The configuration pins the finalized 166-row classification receipt, all three available replay receipts and their manifest and verifier bytes. The docs recovery additionally pins `fleetbench.py`, whose declared overlay makes the pinned SDK available in the actor tree. Its independent integration replay establishes task-local dependency resolution, actual old-fails/new-passes and parser/SDK mutation rejection without an agent run.

The current result is three qualified candidates and a conditional current-rule ceiling of 49, with `redrawn_pool: null`. Source: `benchmark/tasks/eligibility-feasibility.json`, independently checked against the inspected configuration. This uses the same conjunctive evidence rule for every original candidate. The recovery mapping records which tasks have reviewed evidence; it does not choose a desired replacement slate. No benchmark effect metric enters it. The unchanged original draw implementation and seed are retained, and underfill produces no pool. The original pool and all original briefs remain preserved.

I reran `python3 -m unittest discover -s benchmark/tasks -p test_eligibility.py`; all four tests passed. The copied-tree mutation fixture now includes the harness because its bytes are a reviewed execution dependency. This preserves the manifest-drift rejection rather than weakening it. The independent fixture-integration receipt also records five passing overlay tests and two passing documentation-oracle tests. No benchmark actor, pilot, publication or preregistration was executed by these checks.

Final inspected hashes:

- `benchmark/pool/eligibility.py`: `11c6114009a6792e6bb06a1efa2fe795717df2469b99181e24a45f0f7a239c1e`
- `benchmark/pool/draw.py`: `a97341651035632c55a6e7d0e506c03b1a2b1da7e3e995403d6ef6a47fda29c7`
- `benchmark/tasks/eligibility-rule-v1.json`: `53f494088f3737d4aaa17d40e634a1f1b4fa3945638a98d80029ea43523339da`
- Finalized classification receipt: `3c822bca26668b54252c9598bb4528dd5c03ea2a1eb32344a2cfda852e08ef01`

No remaining substantive defect was found in this inspected configuration. Future source population, new safe-equivalence claims or amendments require their own evidence and independent review. The current ceiling is conditional on supplied equivalence evidence and does not establish permanent impossibility of recovering other exact tasks. Any eventual sufficiently populated replacement slate still requires independent row-level review before issue 33 registration.

Final additive binding check: the rule now also pins `task-59-fixture-integration-review.json` in the docs recovery reviewed-files mapping. I independently verified that this hash equals both the actual integration receipt bytes and the nested hash in the pinned independent replay. No algorithm, source fixture or oracle content changed. The final rule SHA-256 is `73de87981eeb59f64d5b0a173ea60c1ab9e926a2a560d546df7ecffbeb637f18`. This closes nested-review drift without changing the preceding verdict.
