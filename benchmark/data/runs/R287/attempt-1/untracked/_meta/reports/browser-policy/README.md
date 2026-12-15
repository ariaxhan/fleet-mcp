---
type: report
status: active
created: 2026-12-15
---
# PR #11 M2 — browser policy evidence

- Local change; PR publication pending. No upstream services contacted.
- Reproduce: `python3 tests/browser-policy.test.py` (also runs first in `npm test`).
- Recorded stdout/stderr: [hook-runs.txt](hook-runs.txt).
- Hook inputs are JSON fixtures; tests invoke the real Bash hook without executing command payloads.
- Read: `cat tests/e2e/smoke.mjs` → hook exit **0**.
- Launch: `node tests/e2e/reader-selection.mjs` → hook exit **2**, `BLOCKED:` stderr asserted.
- Quoted issue bodies pass; node/npx e2e launches, compound commands, and browser binaries block.
- All 12 e2e scripts: in-file not-CI exit-2 guard before executable code; Playwright imports dynamic. Recursive lint covers future scripts.
- Browser-free syntax checks: 12/12 scripts pass `node --check`; hook passes `bash -n`; `git diff --check` passes.
- Code gate: tradition and scope pass; policy tests pass; stops at `sh: esbuild: command not found` (exit 127; dependencies absent). Build not reached.
- Classifier handles shell words, command separators, assignments, common wrappers, and shell `-c`; it is not a general shell interpreter. In-file guards provide a separate local-execution boundary.
