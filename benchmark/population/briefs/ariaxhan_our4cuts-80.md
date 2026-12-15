Overnight forge sweep of the un-swept corners (admin under live moderation, auth, consent, cron internals, media serving) PLUS a self-review of PR #79. Every finding verified against code before fixing; 156 e2e tests green (142 + 14 new regression tests).

**PR #79 self-review caught real regressions:**
- `renderPreview()` called the now-throwing `compose()` with no try/catch (5 of them via un-awaited setTimeouts) → unhandled rejection → frozen edit screen on any frame-PNG blip. Added a `tolerateMissingFrame` preview path; final save still throws.
- `lastGoodFor` was stamped even on the static-fallback path → a refetch hiccup could lock the booth onto generic frames. Now set only on real success.

**New live-facing bugs:**
- `media/[file].js`: an unsatisfiable/inverted iOS Range header threw → 500, aborting video scrub on the share screen. Now degrades to full-body / 206, never 500.
- Board sweep cache (PR #79) was never purged on hide/delete/move → a moderated photo lingered on the projector up to ~25s while the admin's UI showed it gone. All three endpoints now purge the venue's cache.

**Security/robustness hardening (cheap, verified):**
- `PUT /api/settings` was the one admin mutation outside the `/api/admin/*` CSRF gate → added same-origin check.
- `/api/session/consent` (cheapest crypto+DB guest endpoint) had no rate limit → added fail-open limiter.
- Cron secret compared with `!==` → constant-time compare.
- Resend fetch had no timeout → 8s AbortController so a hung email can't starve the minor-purge sweep stage.
- `session/start` expiry compare normalized to explicit UTC (defensive; Workers run UTC).

Deliberately NOT changed tonight (logged for post-event): minor_purge_at 24h→30d (retention policy, needs confirmation, doesn't touch pava), provision-script SQL interpolation (operator-only), client-type flip already has a confirm dialog, SETTINGS KV binding.