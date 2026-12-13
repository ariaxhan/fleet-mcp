## Problem

Branded-plan orders ship without the customer's logo. The Stripe webhook never copies the uploaded logo (or cover) into the events row, so the booth serves an empty `logo_url` and no logo can render — even though the customer uploaded a logo at checkout and paid for branded.

## Evidence (verified live 2026-11-19)

- Appreciation Night order, slug `appreciation-night-0cff8afb`, branded/gallery 168h, Nov 19 2026: D1 events row has `logo_r2_key: null` and the served booth config has `logo_url: ""`.
- The logo file exists in R2 and serves HTTP 200 at `/media/orders/9bd7af27a0fff21241e356f50f8dd356-logo.png` (211,503 B). The upload worked; the copy into the event never happened.
- Code: the Stripe webhook inserts only id/slug/name/email/session/duration/status into events. The only `logo_r2_key` write on events anywhere is the venue-to-event conversion. The booth JS renders `logo_url` when set, so the render path is fine — the data is missing.
- The team order-summary email is the fulfillment trigger by design ("this summary is for fulfillment"), which is why this stayed manual and un-done. Branded fulfillment must not depend on a human noticing the email.

## Fix

In the Stripe webhook (or the order-fulfillment path), copy the order's uploaded logo into the events row (`logo_r2_key`) at order time, so the booth serves it with no manual step. Backfill the Appreciation Night row as the proving case.

Note: the one-row manual apply for Appreciation Night may already be done by the time a lane picks this up — verify the row first. If `logo_r2_key` is already set, the backfill step is done and only the webhook fix remains.

Out of scope for this issue: the cover file. It has no rendering path anywhere in the code, and what it is supposed to become is under separate investigation. Do not invent a cover display here.

## Acceptance

- [ ] A new branded test order (or a replayed webhook) lands with `logo_r2_key` set and the served booth config carrying a non-empty `logo_url` that renders the logo.
- [ ] The Appreciation Night event row has `logo_r2_key` set and its live booth renders the logo.
- [ ] No manual step remains between a branded checkout and the logo rendering.

