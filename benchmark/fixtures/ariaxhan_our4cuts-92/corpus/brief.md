## Problem

When an event reaches the end of its lifecycle, the booth and board don't close — they vanish or fail rudely:

- `/v/<slug>/` for an **expired** event returns a bare plain-text `410 This event has ended.` (no styling, no way out) — `functions/v/[slug]/index.js`.
- `/v/<slug>/` for a **finalized** event (sweep sets `soft_deleted_at`) returns the generic 404 "does not exist", as if the event never happened.
- `/v/<slug>/board` for a finalized event also 404s.

Guests who saved/shared the link (QR codes, group chats) hit a dead end. This is how the `bridgeone` board "disappeared" on 2026-06-08.

## Fix

Treat lifecycle end as **closed**, not **gone**:

- Server-render a graceful "This event has ended" page (HTTP 410) with the same copy as the existing client-side `#screen-event-ended` (en/ko via the event's `default_lang`) and a "Go to our4cuts.com" button linking to the homepage.
- Serve it from both the booth route (expired OR finalized) and the board route (finalized; the board stays live through the 48h post-expiry grace window as today).
- Keep true 404 for slugs that never existed; keep B2B venue soft-delete = 404.
- Share the status-page renderer between the two routes (currently duplicated).