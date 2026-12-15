---
type: report
status: complete
created: 2026-12-15
---
# PR #11 M2 — browser execution policy

- Hook inspects executable/script operands; reads and quoted issue bodies pass.
- Five missing guards added; all 12 e2e scripts now reject CI values other than `true` before dynamically importing Playwright.
- `npm test` enforces guard presence/order and hook classification. Guard probes execute only extracted guard text; hook probes supply JSON, never execute the supplied commands.
- Full code gate: Tradition, PR scope, whitespace, browser-policy tests pass; stops at `sh: esbuild: command not found` (dependencies unavailable).
- PR publication blocked: `gh pr view 11 --json state,headRefName,url` → `error connecting to api.github.com`.

Command: `python3 tests/browser-policy.test.py`

```text
test_every_e2e_has_guard_before_browser_import (__main__.BrowserPolicy.test_every_e2e_has_guard_before_browser_import) ... GUARD exit=2 (CI unset/false/1): tests/e2e/connection-recovery.mjs
GUARD exit=2 (CI unset/false/1): tests/e2e/export-roundtrip.mjs
GUARD exit=2 (CI unset/false/1): tests/e2e/keep-on-device.mjs
GUARD exit=2 (CI unset/false/1): tests/e2e/living-lab.mjs
GUARD exit=2 (CI unset/false/1): tests/e2e/manual-map-artifact.mjs
GUARD exit=2 (CI unset/false/1): tests/e2e/manual-map-storage-upgrade.mjs
GUARD exit=2 (CI unset/false/1): tests/e2e/passages-scrolltop.mjs
GUARD exit=2 (CI unset/false/1): tests/e2e/pdf-fallback.mjs
GUARD exit=2 (CI unset/false/1): tests/e2e/reader-marking-scroll.mjs
GUARD exit=2 (CI unset/false/1): tests/e2e/reader-marking.mjs
GUARD exit=2 (CI unset/false/1): tests/e2e/reader-selection.mjs
GUARD exit=2 (CI unset/false/1): tests/e2e/smoke.mjs
ok
test_execution_is_blocked (__main__.BrowserPolicy.test_execution_is_blocked) ... HOOK exit=2: node tests/e2e/smoke.mjs
HOOK exit=2: node tests/e2e/reader-selection.mjs
HOOK exit=2: CI=true node ./tests/e2e/export-roundtrip.mjs
HOOK exit=2: env CI=true /usr/bin/node --trace-warnings tests/e2e/future.mjs
HOOK exit=2: node --require ./setup.cjs tests/e2e/future.mjs
HOOK exit=2: npx --yes node tests/e2e/reader-marking.mjs
HOOK exit=2: npx ./tests/e2e/future.mjs
HOOK exit=2: cat README.md
node tests/e2e/future.mjs
HOOK exit=2: node > /tmp/e2e.log tests/e2e/future.mjs
HOOK exit=2: cat README.md && node tests/e2e/keep-on-device.mjs
HOOK exit=2: bash -c 'node tests/e2e/smoke.mjs'
HOOK exit=2: /usr/bin/chromium --headless
HOOK exit=2: chrome-headless-shell --no-sandbox
HOOK exit=2: npx playwright test
HOOK exit=2: webkit
ok
test_reads_and_quoted_bodies_pass (__main__.BrowserPolicy.test_reads_and_quoted_bodies_pass) ... HOOK exit=0: cat tests/e2e/smoke.mjs
HOOK exit=0: sed -n "1,80p" tests/e2e/reader-selection.mjs
HOOK exit=0: rg "playwright|chrome-headless-shell|tests/e2e/smoke.mjs" .
HOOK exit=0: gh issue create --body 'node tests/e2e/smoke.mjs; playwright chrome-headless-shell'
HOOK exit=0: printf '%s' 'node tests/e2e/reader-selection.mjs'
HOOK exit=0: node scripts/report.mjs tests/e2e/smoke.mjs
HOOK exit=0: node -e 'console.log("tests/e2e/smoke.mjs")'
HOOK exit=0: npx eslint tests/e2e/smoke.mjs
ok

----------------------------------------------------------------------
Ran 3 tests in 1.238s

OK
```
