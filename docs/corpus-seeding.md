# Personal corpus seeding

`node scripts/corpus-seed.mjs manifest.json checkout-map.json` validates a manifest and prints a dry run. The checkout map explicitly maps authorized `ariaxhan/<repo>` names to local checkout paths. It never scans directories. Source bytes come from `git show <full-commit>:<path>`, not mutable working files. Every entry must match its SHA-256 before publishing starts, and the complete repository allowlist is checked before reading any source.

To ingest operational data, add the HTTPS server origin and receipt path, with `FLEET_SEED_TOKEN` set. The receipt records the manifest hash and every returned version/hash. Each entry derives a deterministic idempotency key from its immutable manifest entry. Replaying with the same token does not create duplicate versions or briefs. Preserve that token identity for retries. An HTTP error stops the remaining entries. Retain completed receipts and rerun the original manifest instead of changing it after a partial failure.

A manifest has schema `fleet.corpus-seed/v1`, `source_observed_at`, and nonempty `entries`. Each entry specifies `kind` (`doc`, `exemplar`, or `brief`), `source` (`repo`, full `commit`, `path`), and `sha256`. Document entries publish immutable source text through `/v1/refs/publish` with explicit `kind` and optional `name`. Brief entries use an explicit `brief` object in the committed manifest, or parse immutable source JSON, with `goal`, `inputs`, `acceptance`, optional `constraints` and `source_ref`, then call `/v1/briefs/create`. Runs are not part of seeding.

`corpus/seed-manifest.json` selects this repository's committed rules as a document and named exemplar, plus task #19 from its execution plan as a structured brief. Its full source commits and SHA-256 values pin the evidence. The brief fields are the selected task's operational contract, not an experimental observation. No benchmark arm runs during seeding.

The manifest and resulting version hashes must later freeze under `bench-prereg-v1` through ariaxhan/fleet-mcp#33. Seeding precedes that freeze so G2 can verify a real personal corpus. No preregistration freeze or benchmark claim is made by this command.
