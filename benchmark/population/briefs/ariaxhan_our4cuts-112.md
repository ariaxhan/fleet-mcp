Fast-follow from the #111 adversarial review (MED finding).

## Problem
Nothing stops a venue owner from creating a SECOND active subscription (re-orders weeks later, or distinct checkouts). Each checkout mints a fresh random slug, so `ON CONFLICT(slug)` doesn't dedup — they get two venue rows + two recurring charges. Also: `provisionVenue` captures `stripe_customer_id` but NOT `session.subscription`, so we can't key cancellation/dedup on the sub id later.

Note: a double-CLICK is NOT the risk (one completed Stripe-hosted checkout). The risk is a genuine re-subscribe. Recoverable (cancel one + refund) but should be prevented.

## Fix
1. Add `stripe_subscription_id` column to venues (migration) and persist it in `provisionVenue`.
2. Before creating a venue Checkout Session, look up an existing active subscription by customer email / stripe_customer_id; if found, redirect to the Stripe billing portal instead of a new checkout.
3. (Finding #4 dedup, research-map row #7.)

Deferred from PR #111 to keep that merge-coordinated PR contained.