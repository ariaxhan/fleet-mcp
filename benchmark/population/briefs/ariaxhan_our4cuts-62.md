Provision the PAVA 25th Anniversary (June 14, 2026) event booth, live by June 11:

- New `events` row: slug `pava`, active, expires 1 week out (booth + board die then, photos archive-purged per cron).
- 5 event-scoped frames from `_meta/frames/pava/` (all 1080x1920 RGBA, transparent slots, portrait boxes).
- Heal 1px top / 4px right transparent export-artifact strips on PAVA-04/05 (would compose as black hairlines).
- Generate specs + SQL from one coords source (`build-pava.mjs`), upload PNGs to R2 `frames/pava/`, apply SQL to prod D1.
- Verify live: /v/pava/, /api/frames?venue=pava, /media/frames/pava/01.png.