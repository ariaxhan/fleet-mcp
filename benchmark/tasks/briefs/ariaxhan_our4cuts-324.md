TEST inbound — no real customer sent this; it exercises the inbound path end to end. Do not email anyone.

## Inbound

- **Type:** inquiry
- **Gmail message ID:** n/a — seeded as the inbound-path test (live watch filings carry the message ID for dedup)
- **Date:** Nov 19, 2026
- **Order:** Appreciation Night, slug `appreciation-night-0cff8afb`, branded/gallery 168h

## Facts

- The customer asks: how long does the branded gallery stay live after the event ends?
- The answer must come from the repo: find the gallery retention / expiry rule in the code (event lifecycle, sweep/finalize, plan duration) and state what the code actually says, with the code path cited.

## Handling contract (inquiry)

Investigate + prepare a draft reply. Post the draft on this issue. Never send any email to a customer without Aria's explicit go-ahead — drafts only, reported to main.

## Acceptance

- [ ] The gallery-retention answer is verified from the repo (code path cited + the retention figure the code states)
- [ ] A draft reply is posted on this issue (correct, plain, no send)
- [ ] Draft reported to main; no customer email sent


---

# Appreciation Night — gallery reply draft

Prepared for [inquiry #324](https://github.com/ariaxhan/our4cuts/issues/324). Test inbound; no real customer message. Draft only; no email sent. Sending requires Aria's explicit approval.

## Draft reply

Your Branded plan includes a 7-day (168-hour) gallery window starting when you press “Start the event,” rather than when the party finishes. After that window expires, there is a further 48-hour grace period for guests to view and download their photos before the gallery is archived and closed. Please download the photos you want to keep before that grace period ends.

## Verified code behavior

Assumption: the supplied Branded / 168-hour order has no extension or manual expiry override. No exact closing date is claimed because the order's activation timestamp was not supplied or queried.

Source revision: `d30d05a8a2751fd6b104dc31b89a753d50dd639f`.

- Plan: [`functions/lib/pricing.js:22–25`](https://github.com/ariaxhan/our4cuts/blob/d30d05a8a2751fd6b104dc31b89a753d50dd639f/functions/lib/pricing.js#L22-L25) sets Branded `durationHrs: 168`. Checkout metadata becomes event `duration_hrs` in [`functions/api/stripe/webhook.js:255–285`](https://github.com/ariaxhan/our4cuts/blob/d30d05a8a2751fd6b104dc31b89a753d50dd639f/functions/api/stripe/webhook.js#L255-L285).
- Clock: [`functions/api/event/start.js:57–65`](https://github.com/ariaxhan/our4cuts/blob/d30d05a8a2751fd6b104dc31b89a753d50dd639f/functions/api/event/start.js#L57-L65) sets `started_at = now` and `expires_at = now + duration_hrs`. Pending rehearsal captures do not start it (`functions/api/session/start.js:94–108`). The code does not measure a separate party-end time.
- Grace: [`functions/api/cron/sweep.js:33`](https://github.com/ariaxhan/our4cuts/blob/d30d05a8a2751fd6b104dc31b89a753d50dd639f/functions/api/cron/sweep.js#L33) defines `PURGE_GRACE_HOURS = 48`. Normal expiry sets `purge_at = sweep time + 48 hours` (lines 140–159); recovery for expired rows missing a deadline uses `expires_at + 48 hours` (lines 176–183).
- Closure: [`functions/api/cron/sweep.js:186–295`](https://github.com/ariaxhan/our4cuts/blob/d30d05a8a2751fd6b104dc31b89a753d50dd639f/functions/api/cron/sweep.js#L186-L295) processes eligible media in batches, archives before deleting from public MEDIA, and sets `soft_deleted_at` only after completion. [`functions/v/[slug]/board.js:38–52`](https://github.com/ariaxhan/our4cuts/blob/d30d05a8a2751fd6b104dc31b89a753d50dd639f/functions/v/%5Bslug%5D/board.js#L38-L52) then returns the ended page. Thus approximately 9 days from activation under normal sweep operation, not an exact 216-hour cutoff; sweep timing, backlog, or failures can delay completion and media can leave the gallery during finalization.
- Private retention: [`functions/api/cron/sweep.js:303–325`](https://github.com/ariaxhan/our4cuts/blob/d30d05a8a2751fd6b104dc31b89a753d50dd639f/functions/api/cron/sweep.js#L303-L325) permanently purges archive copies 90 days after each copy's `deleted_at` (archival time), after event archival completes. Those 90 days are not a public gallery extension.

## Validation

- Existing event-retention tests: `node --test tests/event-retention.test.mjs` — 2 passed.
- Pricing catalog: `npm test -- tests/pricing-catalog.spec.js --project=chromium` — 10 passed; build and Astro check passed (0 errors).
- No production lifecycle command, database write, or email send is needed for this inquiry.


Landed draft: https://github.com/ariaxhan/our4cuts/commit/15834e88fc120817894d90d25c959bc02c5153b6

