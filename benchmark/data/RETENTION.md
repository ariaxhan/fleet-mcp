# Retention policy (fleet-mcp#32)

1. Collected experiment evidence is retained indefinitely: pilot, confirmatory and repeated runs, including failed, negative, interrupted, excluded and superseded runs, raw and redacted transcripts, logs, measurements, outcome artifacts, renders, analysis inputs and outputs, amendments, verifier receipts and archive state snapshots.
2. Benchmark-linked records are never deleted, anywhere (archive, index, ledger, D1 audit rows referenced by an index entry).
3. Destructive lifecycle rules are disabled for evidence. The R2 bucket `fleet-mcp-benchmark-evidence` carries no lifecycle rules; the only Cloudflare default (abort of incomplete multipart uploads) touches unfinished uploads, never stored objects. No tool in `scripts/archive/` has a delete path for objects; journals are append-only and hash-chained, and a correction is a new row.
4. A local spool copy is released only after two independent acknowledged, checksum-verified copies exist. The primary store is never pruned.
5. At least two independent copies are kept (R2 and Muse), plus the primary on Studio. Integrity checks (`verify`) run every sweep; restore drills run before the first run, at the final audit (#41), and after any destination change.
6. Data loss is a failure condition: it is recorded as an incident in the index, never silently reconstructed, and any run whose raw data is missing yields no claim.
7. Changes to this policy are dated amendments; they may only lengthen retention.
