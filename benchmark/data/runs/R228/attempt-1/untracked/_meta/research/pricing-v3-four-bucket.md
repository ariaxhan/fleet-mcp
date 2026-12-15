---
topic: pricing v3 — four commercial buckets
date: 2026-12-15
status: recommendation-only
scope: personal events, corporate events, venue subscriptions, setup and hardware
---

# Pricing v3 — four buckets

This is a proposed price and packaging specification for approval. All amounts are USD, before applicable tax. No prices, checkout behavior, marketing copy, or product entitlements change with this document. Ranges below are research-informed testing/negotiation bands, not customer-selectable prices or approved discounts.

## 1. Bucket definition and evidence

The request names three customer groups but asks for four buckets. This proposal treats **setup / hardware as the fourth commercial bucket**, following pricing-v2's Line 4. Venues still see setup plus their subscription together; setup is not a fourth audience or a fourth subscription tier. Confirm this interpretation when approving the numbers.

| Bucket | Buyer and billing unit | Recommended headline |
|---|---|---|
| Personal events | One host, one event, one-time software pass | $49 / $99 / $149 |
| Corporate events | One organization, scoped activation, quoted one-time project | Starting at $499; request a quote |
| Venues | Restaurants, cafés, grocery; per location, recurring | $99 / $149 / $249 per month, plus setup |
| Setup / hardware | Per new venue location; optional equipment and installation | $199 registration/setup; equipment separately priced |

Source keys used throughout:

- **[R1 — pricing.md](pricing.md):** §§1–6 and Recommendation; $79–$129 restaurant sweet spot, predictable per-location billing, $399 kit with estimated $380 cost. Its one-tier launch recommendation is historical, not adopted here.
- **[R2 — pricing-v2.md](pricing-v2.md):** Lines 1–4 and sensitivity tables; rental $399/$749/$1,299, restaurant $99/$149/$199, grocery $399/$699/$1,499, $399 hardware and $199 local install. Warm relationships support conversion, not a proven 2× price premium.
- **[R3 — pricing-tier-psychology.md](pricing-tier-psychology.md):** Part 1, direct-comp anchors, annual prepay and extra-device recommendations; three choices, $59–$79/device band, annual at ten monthly payments. Treat behavioral conversion percentages as hypotheses, not forecasts.
- **[R4 — competitors.md](competitors.md):** Competitor Profiles, Comparison Table, and The Gap; historical Snappic $29/event, LumaBooth $18–$20/month, BuzzyBooth $69/$129/$179/$500, BarSelfie setup + subscription, quote-led corporate vendors, Korean four-cut aesthetic.

These documents were researched in May 2026. Their competitor numbers are historical inputs, **not newly verified December prices**. The exact our4cuts recommendations below are judgment based on those inputs, not prices proven by market experiments. External prices should be rechecked before publishing comparisons.

## 2. Personal events — three self-serve tiers

Birthdays, showers, and weddings use the same ladder. A wedding label alone does not justify a surcharge. All tiers are BYO compatible device, digital-only, one event URL, one active capture device, and guest access without contact capture. No attendant, tablet, printer, paper, travel, or custom backdrop is included.

| Tier | Exact one-time price | Test band | Proposed scope |
|---|---:|---:|---|
| Celebrate | **$49** | $39–$59 | 72-hour capture window; shared frame library; digital downloads and event board |
| Signature — recommended | **$99** | $79–$119 | Celebrate + one host-uploaded cover and one custom cover design, one revision |
| Keepsake | **$149** | $129–$179 | Signature + one extra week of capture access and two additional cover design variants, one consolidated revision |

**Timing:** propose a 72-hour window from the host-selected start; Keepsake extends that to ten days. Propose downloads/board availability for 30 days after capture closes, then deletion under the approved retention policy. The 30-day period is a future entitlement requiring retention work; do not advertise it against today's event expiry behavior. Hosts should be prompted to download before expiry. No indefinite storage promise.

**Why $49/$99/$149:** [R4] puts software-only entry much closer to $29/event or $18–$20/month than to attended rental prices. Today's [catalog](../../functions/lib/pricing.js) already has a $49 base, $15 uploaded cover, $50 cover design, and $20 extra week. Thus $49 preserves the entry anchor; $99 packages $114 of existing selections at a $15 discount. The $149 tier is a new package hypothesis: the extra week and two design variants must justify its $50 step. It is not a claim of existing checkout support. Design labor is the main margin risk; cap revisions and measure minutes per order.

[R2]'s $399/$749/$1,299 rental ladder is rejected for these digital passes because its print/rental scope differs. Three simple choices apply [R3]'s choice guidance without assuming the cited middle-tier conversion rates will occur here. Use “Recommended,” not an unsubstantiated “Most Popular.”

**Purchase boundary:** self-serve ordering remains the intended motion, but design fulfillment is asynchronous. Proposed design turnaround is two business days after complete assets; orders inside that lead time use library/uploaded assets, with eligibility explained before payment. Do not promise live event support. Multiple simultaneous devices, organizational branding approvals, or an activation brief route to corporate quoting.

## 3. Corporate events — starting at + request a quote

**Proposed public anchor: “Corporate events starting at $499. Request a quote.”** No self-serve corporate tiers. Corporate parties can use the minimum package; public brand activations generally need more scope.

| Scope | Exact recommendation / planning range | Included boundary |
|---|---|---|
| Minimum corporate project | **$499** | One event, one location, one active device, up to 72 hours; one branded cover/frame treatment using supplied assets, one revision; setup call and post-event digital handoff |
| Standard brand activation | **$999 target; $799–$1,499 quote band** | Larger creative/reporting brief or additional device/time needs; itemize scope rather than promise every feature in the band |
| Multi-day / multi-site activation | **$2,499 target; $1,500–$5,000+ planning band** | Bespoke scope and support; no fixed deliverables until quoted |

The $499 minimum is a proposed commercial floor, not a competitor median. [R2]'s $399 self-service rental and $475–$619 attended entry observations provide context; they are imperfect physical-service comps. [R4]'s Snapbar and Movebooth profiles support a quote-led sales motion but do not establish our price. Charge for scoped preparation and delivery rather than claiming enterprise functionality from those comparisons.

**Quote inputs:** date and capture hours, sites/devices, estimated participation, creative assets/revisions, gallery visibility/retention, reporting, support hours, and equipment/travel needs. Explicitly price additional creative/support labor; require estimated direct delivery costs to stay below 40% of the quote (proposed 60% contribution-margin floor before fixed overhead). Re-scope work that fails that floor. The $5,000+ band is not a ceiling or a published rate card.

**Exclusions:** printing, hardware, staffing, travel, bespoke integrations, contractual uptime guarantees, and expedited design are additional scoped items. Do not include lead capture, SMS, CRM syncing, or a custom domain by default. The [canonical product model](../reference/venue-vs-event.md) currently prohibits contact capture for events; corporate contact collection needs a separately approved product/privacy design. Corporate is a commercial segment, not an instruction to create a new checkout type or database table in this change.

## 4. Venues — three subscriptions across restaurant, café, and grocery

One subscription per physical location, including one active capture device. Grocery stores select by delivered scope, not automatically by store category or assumed foot traffic. A second location needs its own subscription and setup; an extra device at the same location does not buy a second location.

| Tier | Monthly | Test band/month | Annual prepaid | Effective monthly | Proposed scope |
|---|---:|---:|---:|---:|---|
| Light | **$99** | $79–$119 | **$990** | $82.50 | One branded frame, private admin gallery, consent-aware contact collection, manual CSV export |
| Standard — recommended | **$149** | $129–$179 | **$1,490** | $124.17 | Light + three active frames, scheduled seasonal rotation, monthly engagement summary |
| Plus | **$249** | $199–$299 | **$2,490** | $207.50 | Standard + up to six active frames, monthly creative refresh (one variant, one revision), weekly summary and priority business-hours support |

Annual is ten monthly payments, a **16.67% discount**, billed upfront, framed as “two months free” [R3]. Rounded effective monthly prices are informational. Monthly cancellation stops the next renewal; propose annual nonrenewal at term end, with refund terms reviewed before rollout. Setup and equipment are never hidden in the monthly equivalent. No automatic usage/overage billing or minimum contact quota.

**Rationale and conflicts resolved:**

- $99 entry is directly supported by [R2]'s Counter proposal and sits above [R4]'s BuzzyBooth Basic $69 with a differentiated aesthetic/service proposition. It also matches the existing catalog, reducing future migration complexity.
- $149 middle follows [R2]'s Dining recommendation and [R1]'s approximate $150 single-tool ceiling. It is easier to defend than [R3]'s $199 middle without demonstrated ROI.
- $249 premium matches the current catalog and [R4]'s historical Simple Booth upper tier. It exceeds [R2]'s $199 Banquet and BuzzyBooth's $179 Premium; capped creative labor and reporting must earn the premium. [R3]'s $399 anchor is rejected for a single-location default until delivered value supports it. Unequal gap spacing ($50 then $100) informs presentation, not proof of willingness to pay.
- [R2]'s separate grocery $399–$1,499 ladder assumes retail-marketing value not yet established. Do not infer impressions from all store visitors or book hypothetical engagement as revenue. Chain procurement, custom reporting, and integrations can receive a scoped proposal outside this standard ladder after discovery; they are not a fourth public venue tier.

**Device add-on proposal:** **$59/month per extra active device at the same location**, test band $59–$79 [R3]; **$590/year** when annual prepaid. For example Standard + one extra device is $208/month or $2,080/year, before setup/equipment. No cross-location pooling or unlimited devices. This add-on requires future entitlement enforcement.

Venues keep a private admin gallery and consent-aware collection; do not sell the event-only public board or promise an “event mode” that silently changes privacy behavior. Feature scopes above are target packaging, not a shipped-feature audit. Rotation, reports, CSV access, creative operations, and support capacity must be verified or delivered before the relevant tier is marketed.

## 5. Setup / hardware — fourth bucket, attached to venue orders

| Item | Exact price | Test band | Billing unit and scope |
|---|---:|---:|---|
| Required registration/setup | **$199 once** | $149–$299 | Per new venue location: registration, brand asset configuration, one initial frame using supplied assets, 30-minute remote onboarding and device readiness check |
| Optional starter hardware kit | **$499 once** | $449–$599 | Per kit: compatible refurbished tablet, stand, light, power/cable; customer-owned; final bill of materials subject to sourcing validation |
| Optional local installation | **$199 once** | $199–$299 | Per location: up to one hour of placement and staff training; limited service area defined in quote; no electrical work or structural installation |
| Remote BYO device path | **$0 hardware** | Fixed | Required $199 setup still applies; device compatibility checked first |

Setup is charged once on the first venue invoice, not on every renewal, frame swap, or device purchase. Initial creative is part of setup; Plus creative refreshes begin in later months. Reopening the same unchanged location should not incur setup again. A new location or requested substantial reconfiguration gets an explicit scope before billing. Personal and corporate preparation is already included in their packages; do not add venue registration to those purchases.

[R2] proposed free BYO onboarding, $399 hardware, and $199 local installation. [R4]'s BarSelfie $351.50 setup and [R1]/[R2]'s BentoBox $1,000 comparison establish precedent for a separate setup fee, but **$199 mandatory registration is a new hypothesis**, justified only if the onboarding deliverables are provided. Track setup-related abandonment; test a transparent pilot waiver before cutting recurring prices.

The $499 kit replaces [R1]/[R2]'s $399 recommendation because the old estimated $380 hardware cost left only $19 before fulfillment. At the same historical cost, $499 leaves $119 (23.85%) before shipping, returns, and warranty provision. This is an estimate, not a fresh supplier quote. Approve equipment sales only after total landed cost and return responsibility are known. Standard shipping must be included in a costed kit or separately disclosed before purchase; no unpriced shipping promise. Printers/consumables are excluded.

**First-invoice examples, no tax/shipping:**

| Venue order | Due initially | Later renewals |
|---|---:|---:|
| Light monthly, BYO | $199 + $99 = **$298** | $99/month |
| Standard monthly, one kit | $199 + $149 + $499 = **$847** | $149/month |
| Plus annual, BYO | $199 + $2,490 = **$2,689** | $2,490/year |
| Standard monthly, kit + local install | $199 + $149 + $499 + $199 = **$1,046** | $149/month |

## 6. Quick wins — value relative to build cost

Effort estimates are provisional engineering days for one developer familiar with this codebase, excluding review and ongoing creative/support work. Verify existing capabilities first; improving discoverability may be cheaper than adding a feature. These are ideas, not implementation commitments.

| Priority | Idea | Estimated effort | Why it punches above cost / research link | Proposed placement and success signal |
|---|---|---|---|---|
| 1 | Curated birthday, wedding, café and seasonal frame packs | 1–2 days plus design | Reuses shared frame engine; aesthetic is the primary wedge [R4, The Gap §1] | Library baseline for all; measure preview-to-purchase and frame selection |
| 2 | Printable branded QR setup card generated from existing slug | 0.5–1 day | Makes BYO setup tangible and helps guests find the booth [R2, Line 4] | All paid plans; measure time to first successful capture |
| 3 | Host preview and device readiness checklist with test capture | 1–2 days | Reduces avoidable event-day support and hardware friction [R1, hardware models] | All tiers; measure support requests per event and setup completion |
| 4 | Share-ready 9:16 composition around existing portrait strip | 1–3 days | Adds a polished social asset without a new capture engine [R2, Dining; R4 aesthetic wedge] | Signature and Standard+ candidate; measure export use, not assumed social reach |
| 5 | Consent-aware CSV export with clear field names | 1–2 days if existing access controls/data support it | Useful CRM bridge without building POS APIs [R4, open questions] | Venue baseline; measure successful exports; exclude event contacts and unconsented data |
| 6 | Small monthly engagement summary from existing counters | 2–3 days if counters exist | Makes recurring value visible [R2 restaurant tiers; R4 venue-first UX] | Standard+; report captures/downloads separately, never call them unique customers or attributed sales |
| 7 | Scheduled seasonal frame switching | 2–4 days if scheduling fits existing config | Fresh appearance without recurring manual tenant edits [R4, The Gap §2] | Standard+; measure adoption and manual creative work saved |

Maintain frame constraints: portrait photo slots, transparent 1080×1920 PNGs, one coordinate source, shared tenant engine. See [project rules](../../.claude/CLAUDE.md). Do not trade low implementation cost for per-tenant code forks.

**Defer:** POS/loyalty integrations, SMS campaigns, AI retouching, printer fleets, multi-location dashboards, bespoke domains, and automatic event/venue mode changes. [R4] identifies several as strategic opportunities; their integration, privacy, operating, or support costs make them poor quick wins. Manual creative refreshes have low engineering cost but recurring labor; cap and cost that labor before selling Plus at scale.

## 7. Approval and validation criteria

Approve the four-bucket interpretation, exact price ladder, corporate minimum, setup obligation, kit contents, annual terms, and proposed entitlements together. A price approval alone does not mean unbuilt features can be advertised.

Before implementation, conduct five personal-host and five venue-buyer interviews plus three corporate scoping conversations. Show the complete first invoice, not only a monthly headline. Test the stated bands with comparable scopes; record objections, budget, selected tier, design minutes, and support time. Small samples are directional, not statistical price validation. For grocery, retain [R2]'s structured buyer interviews and a measured pilot before introducing a separate premium schedule.

Proposed operating gates: at least 60% contribution margin on corporate delivery, at least 80% subscription contribution margin after recurring creative/support costs, and positive hardware contribution after fulfillment/return provision. These are internal decision thresholds, not research findings. If missed, reduce included service or reprice before launch. Track personal event contribution separately because custom design can overwhelm a $99 order. Do not assume [R3]'s middle-tier percentages, [R2]'s warm-sale conversion figures, or estimated foot traffic establish demand.

After numbers and scope are signed off, separate implementation issues should cover catalog/checkout and entitlement migrations, corporate quote handling, retention/privacy, translations/marketing, and delivery readiness. Existing customers need an explicit migration/grandfathering decision before any price change. This recommendation creates no issue-status mirror and makes no live price changes to `functions/lib/pricing.js`, `src/content/*`, or checkout branching.
