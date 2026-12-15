# Remote registration record for bench-prereg-v1

Tag `bench-prereg-v1` points to commit de040a1938d1040a07aa15f66ce880d89375721f (annotated tag; the message carries the SHA-256 of both preregistration files).

- Independent timestamp: RFC 3161 token from freetsa.org over the SHA-256 of `bench-prereg-v1.msg.txt` (tag name, commit, md hash, json hash). Granted 2026-12-15T02:38:48Z (GMT), accuracy 500 ms. Token `bench-prereg-v1.tsr`, request `.tsq`.
- Verify (needs OpenSSL 3 or newer; macOS LibreSSL fails the ESS check; verified OK with Homebrew openssl): `openssl ts -verify -data bench-prereg-v1.msg.txt -in bench-prereg-v1.tsr -CAfile freetsa-cacert.pem -untrusted freetsa-tsa.crt`
- Second record: the annotated tag pushed to origin ariaxhan/fleet-mcp; GitHub records the push time (see the repo's tag and events API).
- The token proves the digests existed no later than the timestamp. No with run, pilot included, had run at that time (zero run records under benchmark/data/runs).
