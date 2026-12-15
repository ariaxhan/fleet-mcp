# Remote registration record for bench-prereg-v1

Tag `bench-prereg-v1` points to commit de040a1938d1040a07aa15f66ce880d89375721f (annotated tag; the message carries the SHA-256 of both preregistration files).

- Independent timestamp: RFC 3161 token from freetsa.org over the SHA-256 of `bench-prereg-v1.msg.txt` (tag name, commit, md hash, json hash). Granted 2026-12-15T02:38:48Z (GMT), accuracy 500 ms. Token `bench-prereg-v1.tsr`, request `.tsq`.
- Verify (needs OpenSSL 3 or newer; macOS LibreSSL fails the ESS check; verified OK with Homebrew openssl): `openssl ts -verify -data bench-prereg-v1.msg.txt -in bench-prereg-v1.tsr -CAfile freetsa-cacert.pem -untrusted freetsa-tsa.crt`
- Second record: the annotated tag pushed to origin ariaxhan/fleet-mcp; GitHub records the push time (see the repo's tag and events API).
- The token proves the digests existed no later than the timestamp. No with run, pilot included, had run at that time (zero run records under benchmark/data/runs).

## Amendment bench-prereg-v2 (fleet-mcp#62)

Annotated tag `bench-prereg-v2` points to commit f760eced45e66c9bcacd94003063fa1d1bfa036b (the message carries the SHA-256 of `benchmark/amendment-v2.md` and `.json`). The v1 tag and files are unchanged.

- Independent timestamp: RFC 3161 token from freetsa.org over the SHA-256 of `bench-prereg-v2.msg.txt`, granted 2026-12-15T05:35:39Z (GMT). Files `bench-prereg-v2.tsr` and `.tsq`; same CA and TSA certificates as v1.
- Verify (OpenSSL 3 or newer): `openssl ts -verify -data bench-prereg-v2.msg.txt -in bench-prereg-v2.tsr -CAfile freetsa-cacert.pem -untrusted freetsa-tsa.crt` (verified OK with OpenSSL 3.5.9).
- The tag is local to the lane checkout at record time; this lane does not push. It must be pushed to origin at the landed commit f760ece, and the push time recorded, before any with run. If landing changes the SHA the token still proves the digests and commit id existed by the timestamp. No arm ran after R203 attempt-2.

### Remote observation for bench-prereg-v2 (fleet-mcp#63)

- The annotated tag was created at f760eced45e66c9bcacd94003063fa1d1bfa036b (an ancestor of origin/main aaf86d3) and pushed to origin ariaxhan/fleet-mcp on 2026-12-14 PT (2026-12-15 UTC lane date). The tag message carries the two amendment hashes from `bench-prereg-v2.msg.txt`.
- `git ls-remote --tags origin 'bench-prereg*'` after the push: `bench-prereg-v1` tag b7fe4ba6e670f3304e923841c9ff826fa20a7cd2, peeled de040a1938d1040a07aa15f66ce880d89375721f (unchanged); `bench-prereg-v2` tag e9b8bd9deda746ee73be3919bda4a134c95d06fa, peeled f760eced45e66c9bcacd94003063fa1d1bfa036b.
- Token re-verified against `bench-prereg-v2.msg.txt` with OpenSSL 4.1.0 (Homebrew): `Verification: OK`. The `.tsr`, `.tsq` and amendment files are unchanged.
- No arm ran.
