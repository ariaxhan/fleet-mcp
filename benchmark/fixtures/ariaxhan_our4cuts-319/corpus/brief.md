## The drop

The self-serve venue checkout silently drops the order notes. In
functions/api/stripe/checkout.js, handleEvent and handleClubs both forward
body.notes into Stripe metadata, but handleVenue never reads body.notes at
all.

The venue order form (src/page-sections/BrandedOrder.astro) collects the notes
and sends them - they contain: Venue type, Location, Devices, Shipping
address, Payment preference, Phone, and free-form Notes. The kit shipping
address therefore ends up in NO system: not Stripe metadata, not the venues
row, not any email.

## Compounding: no team notification for venue orders

provisionVenue (functions/api/stripe/webhook.js) sends NO team email, unlike
event provisioning, which sends the fulfillment summary email (#207). A venue
order with a $399/$799 physical setup kit produces zero team notification:
nobody is told a kit must ship, to whom, or where.

Contrast with the sales-led path: POST /api/inquiry collects kit, kitQty,
express shipping, and a structured ship-to address and emails all of it to
the team. The self-serve path was never finished to the same standard.

## Why this has not bitten yet

No venue has ever come through self-serve checkout: all 12 venues in D1 have
plan=NULL, subscription_status=NULL, billed=0 (verified 2026-11-19). This is
latent - the first self-serve venue order will hit it, and the shipping
address will be lost at the moment the money is taken.

## Also stale (same area, fix in the same pass)

- checkout.js header comment says venue subscriptions are NOT self-serve;
  code and the live form say self-serve since #111.
- inquiry.js header comment says events are the only self-serve flow.
  Same staleness.

## Acceptance

- [ ] Venue checkout forwards order notes into Stripe metadata (same as
      handleEvent/handleClubs) and the provisioned venue row
- [ ] Venue provisioning sends a team fulfillment email that includes the kit
      (basic/premium, qty) and the shipping address from the notes
- [ ] A test covers venue checkout notes passthrough (notes in -> metadata and
      venue row out)
- [ ] The stale NOT self-serve header comments in checkout.js and inquiry.js
      are corrected

