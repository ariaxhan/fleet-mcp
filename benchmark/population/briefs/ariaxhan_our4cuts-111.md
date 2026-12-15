The landing rebuild (#104) is the source of truth for pricing (Aria-approved). Update the authoritative Stripe catalog + checkout + provisioning to match. Coordinated with the landing agent; contract locked.

## New catalog (cents)
- **Event tiers (one-time, mode=payment)** — replaces single `EVENT_BASE`:
  - starter 3900 (48h gallery) · branded 7900 (7d) · signature 14900 (30d)
  - addons unchanged: addon_cover_file 1500 · addon_cover_design 5000 · addon_extra_time 2000
- **Branded/venue plans (subscription, NOW self-serve)** — enable type=venue + reprice:
  - light 14900/mo 149000/yr · standard 24900/mo 249000/yr · plus 39900/mo 399000/yr
  - kits (one-time on 1st invoice): basic 39900 · premium 79900
- **Clubs** — stay lead-based via /api/inquiry (NOT a self-serve SKU this round).

## Contract (client → POST /api/stripe/checkout; server owns price)
- event:  { type:'event', plan:'starter|branded|signature', addons:[keys], name, lang, customer_email?, logo_url?, cover_url?, design_request?, notes?, ad_inquiry? } → mode=payment. **Gallery duration is server-owned from the tier** (48h/7d/30d) → set on the event row by the webhook.
- venue:  { type:'venue', plan:'light|standard|plus', billing:'monthly|annual', kit:'basic|premium'|null, name, customer_email } → mode=subscription.

## Routes (zeno's order pages)
- events /events/order/ · branded /restaurants/order/ (+ko/es). success_url /order/success/; cancel_url = the order page.

## Files
lib/pricing.js · functions/api/stripe/checkout.js · functions/api/stripe/webhook.js (event duration + venue-subscription provisioning).

## Sequencing
This catalog PR merges to main FIRST, then landing #104 in the same sitting (charged price must equal displayed price; the new prices replace the live $49 page).

## Acceptance
- [ ] Event tier price + server-owned gallery duration provisioned correctly
- [ ] Self-serve venue subscription checkout (mode=subscription) + kit on first invoice
- [ ] Client amount still ignored (server-authoritative); same-origin + inert-503 preserved
- [ ] Webhook idempotent for both payment + subscription completion
- [ ] Tests: catalog math, contract validation, inert-mode