The site says "We set up your custom frame and send your link in 1-2 business days" in at least 4 places (events page, order page, contact page, FAQ).

But the Stripe webhook delivers the booth link instantly upon payment. Verified in functions/api/stripe/webhook.js — the webhook creates the event and emails the booth link immediately. A real paid order on Aug 16 received its link one second after payment.

A customer buying Thursday for a Saturday event reads "1-2 business days" and thinks they won't get their link until Monday, after their event. They either don't buy or panic after buying.

Fix: Update copy to reflect reality. Starter (standard templates, no custom frame) should say "instant delivery." For Branded/Signature, clarify the actual frame-setup time if manual work is still needed, or say instant if the logo auto-fulfillment (commit ad3c6fc) covers it.

Files: src/content/events/en.ts, src/content/eventsOrder/en.ts, src/content/contact/en.ts (plus ES/KO equivalents).

Source: our4cuts improvement investigation, Nov 24, 2026. Aria approved filing.

## Acceptance
- [ ] Copy updated in all locations (events, order, contact, FAQ) across EN/ES/KO
- [ ] Starter tier says "instant delivery" or equivalent
- [ ] Branded/Signature copy accurately reflects actual setup time
- [ ] Verified live on our4cuts.com

