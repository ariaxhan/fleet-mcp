## What happened

A customer bought a Starter event booth on 2026-08-15 (`plaza-college-bsn-grads-cc6b364c`, session `cs_live_a1Uyvj...GqYrL`). Her event was **the same day as the purchase**. She emailed on 2026-08-17:

> "I need to cancel the order please as the event was held day of purchase but I was unable to have access to it. I was unaware of the need for additional assistance to have access."

Full refund promised. Money side is being handled separately; this issue is the product defect.

## Why this is not just a one-off

`functions/api/stripe/webhook.js` already auto-delivers the booth link (`${origin}/v/${slug}`) on `checkout.session.completed`, and `functions/v/[slug]/index.js:77` only blocks on `status === 'expired'` or `soft_deleted_at` — so a `status='pending'` event *should* render a working booth with global default frames. The customer's experience contradicts that. Something between "we sent the link" and "she used the booth" broke, and we have no signal telling us which.

## Investigate (in order)

1. **Was the booth-link email actually delivered?** Check the Resend send log for `alli.casas@live.com` around 2026-08-16T00:23Z. Per `[[cloudflare-pages-secret-rebind]]`, a `{ok:true}` 200 is not proof of delivery. Live/Outlook addresses are a common spam-filter casualty.
2. **Does a `status='pending'` event with no venue-specific frames and possibly-NULL `expires_at` actually produce a usable booth?** Load `/v/plaza-college-bsn-grads-cc6b364c` and confirm end to end, capture → gallery.
3. **Did she ever hit the URL?** Any request logs for that slug.

## Fix candidates (pick after investigation)

- Show the booth link **on the checkout success page**, not only in an email. Email-only delivery is a single point of failure for a time-critical purchase.
- Same-day orders need explicit handling: either surface "your booth is ready now, here is the link" prominently at purchase time, or state the real lead time before payment so nobody buys expecting same-day use.
- The order-summary email to the team should flag same-day / imminent events so a human notices while it still matters. This one sat for ~39h.
- Consider a delivery-failure alarm: a paid event whose booth-link email did not confirm delivery should page loudly, consistent with the loud-failure work in #207.

## Acceptance

- Reproduced: we can state which of the three checks above failed, with evidence.
- A buyer completing checkout sees a working booth link without needing email.
- A same-day purchase either works unattended or is prevented/disclosed before payment.