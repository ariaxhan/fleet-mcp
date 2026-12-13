# Benchmark data archive (deliverable 4, fleet-mcp#32)

Tool: `scripts/archive/fleet_archive.py` (Python 3 standard library plus `openssl`). Tests: `python3 tests/archive.py`.
Archive root (outside the repo): `~/Library/Application Support/fleet-mcp-archive` (override `FLEET_ARCHIVE_ROOT`).

## Files in this directory

| File | Role |
|---|---|
| `DATA_INDEX.md` | Human index, generated from the append-only index (`fleet_archive.py index`). Never hand edited. |
| `index.jsonl` | Committed copy of the append-only, hash-chained artifact index (copied from the archive root at each milestone). |
| `expected-runs.jsonl` | Committed copy of the expected-run ledger (machine form). The human ledger is `ledger.md` (fleet-mcp#28). |
| `RETENTION.md` | Committed retention policy. |
| `archive-recipient.pem` | Public certificate raw transcripts are encrypted to. The private key is never in the repo. |

## Collection matrix

Every artifact class below has an index `kind`. A run is capture-complete only when the ledger's `required_kinds` all appear in the index for that run; `reconcile` reports every gap, and a ledger row is never removed (a missing, failed or excluded run keeps its row with the reason).

| Class | Kind | Required per run |
|---|---|---|
| Baseline fixtures | `baseline-fixture` | no (per fixture set) |
| Pilot, confirmatory, repeated runs | `pilot-run`, `confirmatory-run`, `repeat-run` | run manifest |
| Failures | `failure` | when it occurs |
| Interruptions | `interruption` | when it occurs |
| Exclusions | `exclusion` | when it occurs |
| Amendments | `amendment` | when it occurs |
| Raw transcript (encrypted) | `raw-transcript` | yes |
| Redacted transcript | `redacted-transcript` | yes |
| Redaction manifest | `redaction-manifest` | yes |
| Tool log | `tool-log` | yes |
| Server log | `server-log` | yes |
| Upstream log | `upstream-log` | when upstream is called |
| Measurements | `measurement` | yes |
| Outcome artifacts | `outcome-artifact` | yes |
| Renders | `render` | when produced |
| Analysis inputs and outputs | `analysis-input`, `analysis-output` | per analysis |
| Verifier receipts | `verifier-receipt` | before publication |
| Archive state | `state-snapshot` | every sweep |

## Capture

1. The harness drops files at `<root>/inbox/<run>/<kind>/<file>` (or calls `capture`). Nothing else is needed.
2. `sweep` (launchd, every 60 s: `scripts/archive/com.aria.fleet-mcp-archive.plist`) spools with fsync, checksums, indexes, uploads to every destination through a pending name plus atomic rename (resumable: rerun repeats only what is unacknowledged), re-reads and checksums the remote copy, appends an acknowledgement, snapshots the journals, and moves the source to `inbox/.ingested/` (never deleted).
3. The spool staging copy is released only after acknowledgements from two distinct destinations. The primary object store is never pruned.
4. `reconcile` compares the index to the ledger; `verify` re-hashes every copy at every destination.

## Destinations

`r2:fleet-mcp-benchmark-evidence` (Cloudflare R2, no lifecycle rules), `ssh:muse:...benchmark-archive-v2` (Muse VM, off Cloudflare, the independent second copy), `dir:` local mirror (same host as primary; a convenience copy, not counted as independent).

## Secret-handling rule

Secrets are kept out of capture where avoidable (harness environments pass no tokens into transcripts). Raw transcripts are encrypted (CMS, AES-256, to `archive-recipient.pem`) before they touch any store; a redacted copy is kept as a separate artifact and a `redaction-manifest` records raw, plaintext and redacted hashes plus every redaction (label, offset, length, never the secret). The private key lives in `~/Library/Application Support/fleet-mcp-archive-keys/` on Studio and in `archive-keys/` on Muse (mode 600); losing it loses raw transcripts, so both copies are kept. Redacted copies are the only transcripts used in public material.

## Restore drill

`fleet_archive.py drill --from <destination dir> --to <empty dir> --key <private key>` restores the newest state snapshot from one destination alone, checks every object hash and journal chain, and decrypts every raw transcript against its manifest. Receipts: `benchmark/data/drills/`.
