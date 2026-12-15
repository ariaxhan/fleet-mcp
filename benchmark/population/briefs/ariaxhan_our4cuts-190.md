Make /clubs/ pay directly by card like the other order pages, and match the restaurants/order layout.

- New CLUBS_PLAN + CLUBS_SIGNUP in lib/pricing.js (\/mo or \/yr recurring + \ one-time signup) + computeClubsItems.
- /api/stripe/checkout accepts type 'clubs' (mode=subscription), server-owned pricing.
- Webhook provisions clubs like a venue (reusable booth /v/<slug>), subscription lifecycle reused.
- Clubs.astro: billing + payment + summary + submit moved to the left column above 'Just one event?' (matches restaurants/order); submit now creates a Stripe Checkout Session instead of an inquiry.