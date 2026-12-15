## Two-layer defect, reported by Aria (2026-07-10): event orders arrive unstable / without images

**Layer 1, frontend silently drops failed uploads.** `src/page-sections/EventsOrder.astro` `uploadFile()` returns `null` on ANY failure (server 4xx/5xx, network drop mid-upload, magic-byte rejection) and the submit flow proceeds straight to Stripe checkout with `logo_url: null`. The customer pays; the order arrives without the promised asset; neither side is told.

**Layer 2, images that DO upload go nowhere.** `functions/api/stripe/webhook.js` sends only the customer booth-link email. `logo_url` / `cover_url` / `design_request` / `notes` / `ad_inquiry` metadata is consumed by nothing; there is no team notification at all. Fulfillment requires digging Stripe dashboard metadata per order.

## Fix
1. `uploadFile()` throws with the server's error detail (one automatic retry on network failure); a selected file that fails to upload STOPS the form before payment. No-file-selected stays a legitimate null.
2. Team order-summary email on first event creation: plan, slug, asset links, design request, notes, contact, session id, with loud MISSING flags when a plan-included asset was not attached. Always logged even if email delivery fails (inquiry.js pattern).
3. Tighten `ORDER_MEDIA_RE` (svg was removed from the upload allowlist; the metadata regex still accepts it).