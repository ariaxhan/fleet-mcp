## Problem

Idle booth iPads currently sit on the plain landing screen. Venues want a full-bleed **attract mode** (ambient standby art) that draws guests in when nobody is using the booth, then gets out of the way instantly on tap.

## Feature

- **New public endpoint** `GET /api/standby?slug=<slug>` — serves the newest per-venue standby image from R2 (resolves by R2 upload time across png/jpg/webp so an old format never masks a newer one). Safe MIME, `ETag`, `Cache-Control: public, max-age=60, must-revalidate`, `X-Content-Type-Options: nosniff`. `400` on bad slug, `404` when no asset exists (`no-store`).
- **Booth attract mode** (`public/v/`): full-bleed ambient screen over booth chrome; tap-to-wake to landing; landing idles back to ambient after 90s; Wake Lock acquisition + reacquisition on visibility change; no mid-session interruption; delayed-image race protection (a slow standby response can never interrupt a session or an engaged landing).
- **404 = graceful no-op**: a venue with no standby asset stays on landing indefinitely.
- Admin standby upload now returns the usable public `/api/standby?slug=` URL.

## Verification

- Endpoint unit tests + booth browser tests (`tests/ambient-standby.spec.js`).
- Live end-to-end against `wrangler pages dev` with a seeded R2 standby: full-bleed ambient at iPad geometry, tap-to-wake, 90s idle return, and 404-no-standby fallback all confirmed in a real browser.
- Full local suite shows zero new failures vs main baseline.

Still needs a physical-iPad pass for Low Power Mode / Guided Access / Auto-Lock Wake Lock behavior (system policy can release the lock; a desktop browser can't prove that bit).