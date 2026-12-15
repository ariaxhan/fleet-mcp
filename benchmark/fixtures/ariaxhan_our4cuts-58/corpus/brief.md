## Goal

Restructure the offering into four pricing buckets and document exact prices + ranges with rationale traced to existing research (`_meta/research/pricing*.md`, `competitors.md`):

1. **Personal events** (birthdays, showers, weddings) — 3 self-serve tiers
2. **Corporate events** (corporate parties, activations) — "starting at" anchor + request-a-quote
3. **Venues** (restaurants/cafés/grocery, recurring) — registration/setup fee + 3 monthly subscription tiers

Plus: quick-win feature ideas that punch above their build cost.

## Deliverable (this issue)

A research/spec doc at `_meta/research/pricing-v3-four-bucket.md` — recommendations only, **no live price changes** to `lib/pricing.js` or the marketing content in this PR. Implementation tracked separately once the numbers are approved.

## Out of scope

- Actually editing `functions/lib/pricing.js` amounts
- Editing `src/content/*` price figures
- Building the corporate quote flow / new checkout `type` branching

Those follow in implementation issues after sign-off on the numbers here.