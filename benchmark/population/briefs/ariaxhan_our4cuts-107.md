## Symptom
Converting a client from **event → venue** (or vice versa) makes the booth show the **global default frames** instead of the client's uploaded custom frames. Re-converting back **restores** them — so nothing is actually deleted.

## Root cause
Custom frames are owned by `frames.venue_id` **XOR** `frames.event_id`. The booth's frame query (`functions/api/frames.js:69-76`) resolves the **live** owner id and selects `WHERE venue_id = ?1 OR event_id = ?1 OR (both NULL = global)`.

`/api/admin/client-type` (`functions/api/admin/client-type.js`) flips which table holds the live row but **never re-keys the frames**. After event→venue the booth resolves the *new* `venue_id`, the custom frame still holds the old `event_id` → matches nothing → falls back to globals. The frame is **orphaned, not overwritten** (hence reconvert restores it).

Precedent: migration `0017_church_to_event.sql` repointed church's frames (`event_id` SET, `venue_id` NULL) **by hand** — the toggle should do this automatically.

## Fix
On conversion, re-key this client's custom frames onto the new owner id (concrete source id only, so globals — both ids NULL — are never touched). Regression test: seed an event with a custom frame, convert to venue, assert the frame still resolves via `/api/frames`.

## Acceptance
- [ ] Custom frames survive event→venue and venue→event conversions
- [ ] Global default frames are never re-keyed or altered
- [ ] Regression test fails before / passes after