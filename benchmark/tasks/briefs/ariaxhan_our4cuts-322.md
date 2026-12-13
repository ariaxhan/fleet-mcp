## The stuck row

Event bridgeone is expired (expires_at 2026-06-04) but will never finalize:

- status = expired
- purge_at = NULL
- soft_deleted_at = NULL
- media_archive_completed_at = NULL

The sweep finalize stage (functions/api/cron/sweep.js) only selects expired
events with purge_at IS NOT NULL, and the expire stage is the only writer of
purge_at - it sets purge_at when it flips a row to expired. bridgeone was
flipped to expired by some other path (older sweep version or manual change)
without a purge_at, so no stage will ever pick it up again.

Consequences: the event board stays publicly live indefinitely (the board
route only closes on soft_deleted_at), and its media is never archived to
the ARCHIVE bucket. Verified 2026-11-19: 6 of 7 expired events finalized
normally (soft_deleted_at set, media archived Sep 24-27); bridgeone is the
only stuck row.

## Acceptance

- [ ] bridgeone is finalized (soft_deleted_at set, media archived, board closed)
- [ ] The sweep handles the class: already-expired rows with NULL purge_at
      get a purge_at (e.g. expires_at + 48h, already past, so they finalize
      on the next run) - or finalize accepts them directly
- [ ] A D1 check confirms no other expired event is stuck with NULL purge_at
      and NULL soft_deleted_at

