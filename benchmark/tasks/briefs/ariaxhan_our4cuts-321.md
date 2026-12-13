## The stale claim

The site still advertises promotional prices valid through September 30,
2026. Today is 2026-11-19 - the date expired about seven weeks ago. The
claim is site-wide, in all three locales:

- Site nav banner (rendered on every page via src/components/Nav.astro:53):
  content/en.json:139, content/ko.json:139, content/es.json:139
  ("Promotional prices are valid through September 30, 2026.")
- Pricing page: src/content/pricing/{en,ko,es}.ts (meta description + lead)
- Events page: src/content/events/{en,ko,es}.ts (sub + note - "Red prices
  are promotional and valid through September 30, 2026.")
- Restaurants page: src/content/restaurants/{en,ko,es}.ts:foot

Verified live 2026-11-19: the claim appears twice in the built
dist/restaurants/index.html and in the live nav banner.

## Decision needed, then a fix

This is a pricing decision, not just a copy edit: either the promo is
extended (new end date) or the promo is over (remove the claim AND verify
the listed prices are still the intended current prices - if the red prices
were promo prices, the regular prices may differ). Parents own
marketing/sales, so the call is theirs; this issue tracks the decision and
the resulting copy change.

## Acceptance

- [ ] A pricing decision is recorded on this issue: promo extended with a new
      end date, or promo ended
- [ ] No page in any locale shows an expired promo validity date
- [ ] If the promo ended, the listed prices are confirmed as the current
      intended prices (or corrected)

