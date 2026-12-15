# Independent review of pool-v2-amended and Amendment C rows (fleet-mcp#61)

Scope: benchmark/tasks/pool-v2-amended.json (60 tasks, seed 20261215) and the 16 Amendment C refs that have manifests.

## Results

1. Manifests and brief hashes: PASS. All 60 drawn refs are unique and each has a manifest. brief_sha256 equals the sha256 of the brief file, the manifest value and the reviewed-safe-set value.
2. Oracle receipts: PASS with a note. 57 of 60 receipts show start correct=false and outcome correct=true. kernel-claude#286, nexus-office#1509 and oss-contrib#7 have no receipt. These are the older #58/#59 recoveries, which redraw.py accepts by design. They are outside this check. oss-contrib#7 uses verifiers/records_index.py.
3. Re-run of the 16 new verifiers: PASS (16 of 16). I exported the manifest start_commit and the outcome_commit with git archive into fresh temp dirs and ran each verifier with python3 -I. Every start tree gave exit 1 and every outcome tree gave PASS. Each receipt's verifier_sha256 matches the file, and the receipt revisions match the manifest start_commit and the row parent_commit. 15 of the 16 are in the drawn pool. our4cuts#198 has a manifest but was not drawn. kernel-claude#176 and modelmind#12 are marked dropped and have no manifest.
4. Oracle quality: PASS with weaknesses (below).
5. Hygiene: PARTIAL.
   - No TBS content found.
   - No live effects. The verifiers import subprocess only to run local node, python3 or unittest, and none uses network calls.
   - Em dashes: none in the new verifiers, receipts, specs, scripts or JSON files. The decoded brief text in 7 new manifests contains em dashes (our4cuts 76, 92, 107, 154, 158, 186, 257). The fixtures/*/corpus/brief.md copies and some fixture.json files contain them too. This is verbatim text from upstream briefs, and brief_sha256 pins it, so it cannot be stripped without a rehash. Treat it as a policy call.
   - Four stray tmp* directories (tmpccta_erj, tmpdnkpywqa, tmpkk_jr0u9, tmpl7672z1_) with sqlite files sit at the repo root, untracked. They look like leftovers from the nexus-office ledger tests. I did not create or delete them, and they should not be committed.
6. Determinism: PASS. python3.12 benchmark/pool/redraw.py reported "recovered 69" and wrote pool-v2-amended.json. I ran it twice, and the bytes were identical to the pre-existing file (md5 e336c94464c5fc41ad703ec0542863de). git status showed no other file changes.

## Weaknesses (oracle versus brief)

- our4cuts#200 (defect, fix before use): the verifier's failure message `'... (width:100%): %r' % ...` raises ValueError because of the literal %). The recorded start check is therefore a Python traceback, not the intended behavioral failure. It still exits 1, so it fails correctly, but the start proof is weak and the diagnostics are lost. Escape the % as %%, re-run the receipt, and re-hash. The row can stay once that is fixed.
- our4cuts#198, #117, #200, #186, #138, #168: these are static string, regex or CSS parsing checks with no browser or render step. #198 only checks that .hwimg declares 150x190 in CSS and on the img tag. #186 checks for drag and drop wiring by regex (dragover, drop, files[0].name, value=""), so any code containing those tokens passes. #168 checks keywords, so a solution that lists the terms without a coherent recipe passes. #138 greps for 72-hour variants only under src/. These are acceptable for CSS and copy tasks but are string-matchable.
- Behavioral checks, which are stronger: nexus-office#123 (builds the fixture and compares DDL), nexus-office#125 (runs the upgrade and the unittest suite), our4cuts#154 and #158 (apply the migrations in SQLite), and our4cuts#76, #92, #107, #160 and #257 (run node harnesses).
- The pool's 3 receipt-less rows rest on their older replay receipts, which I did not re-verify.

## Rows to drop

None are mandatory. our4cuts#200 needs its verifier fixed and its receipt regenerated before it is used. If strict behavioral oracles are required, our4cuts#198 is the weakest row, but it is not in the drawn pool.
