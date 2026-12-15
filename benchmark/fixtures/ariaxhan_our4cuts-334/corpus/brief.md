## What happened

Bridgeone is a permanent test event, meant to be always on. On Nov 19, 2026 ~21:30 PT the hourly sweep soft-deleted it.

The chain: bridgeone expired Jun 4, 2026 with purge_at NULL, so the sweep skipped it (the #322 bug). The #322 fix (5139bb9) added a repair stage that set purge_at = expires_at + 48h for such rows. The next sweep then finalized bridgeone: media archived, soft_deleted_at stamped Nov 20 05:30 UTC. The booth and board returned 410 Gone from then until the manual restore on Nov 24.

Restored Nov 24: status back to active, expires_at set to 2099-01-01, purge_at and soft_deleted_at cleared, archive markers cleared. Booth and board verified 200. All 43 sessions intact; no media was ever deleted from MEDIA (0 deleted_media rows).

## The gap

Nothing in the code marks an event as permanent or test-only, so any sweep repair that targets expired rows can finalize one. The 2099 expiry protects bridgeone from the current EXPIRE stage, but it is a workaround, not a guard: a future repair or logic change could hit it again, and the next permanent test event gets no protection at all.

## What to do

Add a durable marker for permanent/test events that the sweep honors in every stage (expire, repair-expired-deadlines, finalize): for example an is_permanent flag on events, or an exemption list the sweep reads. Bridgeone carries the marker. The sweep must skip marked events entirely, and the admin UI should show the marker so nobody un-marks one by accident.

## Acceptance

- [ ] Bridgeone (and any event marked permanent) is skipped by every sweep stage
- [ ] A regression test covers it: a permanent event with an old expires_at and NULL purge_at survives a full sweep run unchanged
- [ ] The marker is visible in the admin event view

