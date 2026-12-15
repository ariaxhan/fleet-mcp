# Benchmark task pool (fleet-mcp#28)

Status: assembled, NOT preregistered, NOT frozen. No "with" run has occurred.

Reproduce, in order (each step is deterministic given its input):

1. `python3.12 benchmark/pool/snapshot.py` freezes the eligible candidates and their briefs from the runner ledger (read-only) and GitHub issue bodies. Output: `candidates.json`, `briefs/`.
2. `python3.12 benchmark/pool/draw.py` runs the seeded stratified draw (seed 20261212). Output: `pool.json` (60 tasks, rule text, per-task rank, 10 pilot, 50 confirmatory, disjoint by assertion).
3. `python3.12 benchmark/pool/baseline.py` measures baseline waste on the pool. Output: `../data/baseline-waste.{json,md}`.
4. `python3.12 benchmark/pool/ledger.py` writes the expected-run ledger `../data/ledger.md`.

Step 1 reads live state, so rerunning it later may change `candidates.json`; steps 2 to 4 reproduce byte-identically from the committed `candidates.json` (its SHA-256 is recorded in `pool.json`).

## Eligibility (mechanical)

Runner task in state `done`; repo in the personal allowlist (nexus-office, Vaults, kernel-claude, our4cuts, paper-rooms, llm-bench, oss-contrib, modelmind, model-familiarity-engine); fleet-mcp excluded (its tasks build the treatment); no TBS pattern in title or brief; the ledger outcome note records a commit (the verifiable outcome); the issue body (the recorded brief) is retrievable. Exclusion counts are in `candidates.json` stats.

## Waste-class strata

Assigned from ledger metadata and title only, first match wins: continuity (2+ non-done attempts before done), polling (state-check titles), reference (docs and brief titles), reexecution (all other). These patterns and the floor of 8 per stratum are design decisions, not measured results. The reference stratum has only 6 candidates, so the pool takes all of them. Memory waste (recall adoption) is a per-task measurement, not a stratum.

## Known limits (reported, not hidden)

- Baseline trace coverage is thin: only Codex attempt logs carry command traces and most attempt directories were offloaded. 7 of 60 pool tasks (1 of 10 pilot) have a Codex trace. Repeat-read, polling, sleep and recall rates are therefore UNPROVEN as pool-level baselines. To prove them: recover offloaded attempt logs from `/Volumes/Vaults4TB/Archive` or instrument the pool tasks' next runs, then rerun `baseline.py`. Attempts-per-task and non-done rates come from the ledger and cover all 60 tasks.
- The pool is drawn from tasks that already completed, so it is biased toward tasks that finished. Runner-operations tasks dominate (nexus-office, Vaults).
- Ledger outcome notes are runner records, not an independent oracle. Re-verifying each outcome is harness work (#29).

## Revision note

First draw (commit 0d3418c) used a TBS pattern that only caught `tradition-harness`; the independent verifier flagged three briefs mentioning "Tradition". The pattern was widened to `tradition` and the whole pipeline rerun from scratch (documented re-run, not a hand swap). The first audit is kept at `benchmark/verification/pool-audit-v1.md`.

## Verifier audit

Final pool audited independently: PASS WITH DISCLOSURES (`benchmark/verification/pool-audit.md`). Disclosures to carry into the preregistration: the pool is a completed-task sample dominated by nexus-office runner operations (57%); strata come from title patterns, so the reference stratum is oversampled (10% of pool vs 4% of candidates) and reexecution undersampled (35% vs 44%), requiring stratum weights for population claims; traced baseline metrics cover 7 of 60 tasks (1 of 10 pilot) and one task supplies 136 of 282 re-reads; all traced tasks already use recall, so recall adoption is at ceiling; the non-done attempt rate includes runner machine interruptions; outcome notes are runner self-reports.

## Executable-input recovery (#58)

`python3 benchmark/tasks/preflight.py --source-root /Users/slowember/VaultsInternal/CodingVault --output benchmark/tasks/source-recovery.json` performs read-only object identity checks on the six selected personal-project source repos. It does not read source blobs, start agents, create a worktree, reset a store, or freeze registration. Exit 1 means missing executable inputs, never a successful readiness result. Omit `--source-root` for a checkout-only audit.

The receipt preserves all 60 original rows, verifies shared brief hashes, and distinguishes outcome commits and parent recovery candidates from proven pre-task states. Title risk markers flag potential live effects for manual review; absence of a marker is not safety certification. An outcome commit or its parent alone never establishes correctness or original starting-state provenance.

`manifests/ariaxhan_oss-contrib-7.json` recovers one safe index task at the immutable pre-index source commit. Its independent oracle checks semantic links required by the original acceptance, rather than matching completed README bytes. `records-index-oracle-receipt.json` records old-fails/new-passes validation without executing an agent or live operation. The fresh baseline memory is a real AgentDB export-json snapshot with zero rows, identically for both arms, and is explicitly not historical recovered memory. Restore uses AGENTDB_ROOT and the CLI init/import-json schema path; clean-memory-receipt.json records an isolated restore and direct zero-learning check. No host or global database was read. The pinned treatment corpus contains only the exact shared brief, with no completed implementation. Timeout and network restrictions are design decisions, not measured effects. Source commit availability was checked on the actual canonical personal repo.

The remaining manifests are absent rather than fabricated. Original live account, storage, device and voice tasks require safe equivalence evidence or an explicit independently reviewed pre-freeze eligibility amendment. No fixture-only code task can silently claim those original live outcomes. `source-recovery.json` records the per-row missing fields and full source object identities so recovery can continue without changing the draw.

Validation: `python3 -m unittest discover -s benchmark/tasks -p 'test_*.py'`. Local-model shadow collection was ineligible at the implementation contract stage: no existing isolated failing acceptance test covered historical source recovery, and the object checks require canonical source checkouts outside a credential-free copied tree.
