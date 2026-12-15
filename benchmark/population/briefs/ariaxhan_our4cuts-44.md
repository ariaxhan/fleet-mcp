## Symptom
Running `npm test` on clean `main` (no local changes), these fail on **both** `chromium` and `ipad-webkit` — confirmed pre-existing, not introduced by any in-flight PR:

- `tests/layout.spec.js:82` — booth screen centering, content screens stay centered @375 (and @768/@1440 flake on ipad-webkit).
- `tests/seo.spec.js:93` — canonical is absolute, self-referencing, trailing-slashed.
- `tests/seo.spec.js:120` — JSON-LD: events page emits Product + Offer(\$49) + BreadcrumbList.
- `tests/settings-cas.spec.js:61 / :89 / :120` — concurrent hide-toggle CAS (lost-update, burst-survival, unrelated-hide-doesn't-un-hide).

## Notes
- Surfaced while fixing #41 (marketing nav assertion). Kept separate to keep that PR a one-line fix.
- `settings-cas` looks like a seed/concurrency-timing issue (test pulls `church:e2epinned` but asserts bare `e2epinned`); `seo` looks like assertion vs current head/JSON-LD output drift; `layout` is a screenshot/centering baseline.
- Repro: `npx playwright test tests/layout.spec.js tests/seo.spec.js tests/settings-cas.spec.js`

## Done =
- Each spec passes on both projects, or the assertion is corrected to match intended behavior (not deleted).