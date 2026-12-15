---
type: chronicle
status: active
created: 2026-12-15
---
# Browser policy hook — PR #11 M2

Commission: [merge train](../../commissions/active/2026-08-07-merge-train-to-testflight.md).

- Replaced whole-command trigger grep with Python shell-word execution classification, called by the existing Bash hook.
- Added missing in-file CI guards; moved all guards before executable code; converted remaining static Playwright imports to dynamic imports.
- Added recursive guard lint and real-hook regressions to `npm test`.
- Evidence: [recorded hook runs](../../reports/browser-policy/hook-runs.txt), [PR evidence](../../reports/browser-policy/README.md). Reads/quoted bodies pass; direct launches block; 12 guard checks and syntax checks pass. No browsers launched.
- Code gate stopped at `sh: esbuild: command not found`, exit 127. Dependencies absent; build not reached. Tradition and scope passed.
- Local change only. PR publication and full dependency-backed code gate remain pending; task prohibits live upstream access.
