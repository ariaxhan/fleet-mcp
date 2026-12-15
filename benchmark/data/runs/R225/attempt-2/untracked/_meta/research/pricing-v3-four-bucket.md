---
topic: pricing v3, four commercial buckets
status: recommendation-only
scope: proposed prices and packaging, pending owner approval
sources: pricing.md, pricing-v2.md, pricing-tier-psychology.md, competitors.md
---

# Pricing v3: four buckets

Recommend personal events at **$49 / $79 / $129 per event**, corporate events **starting at $299 with a quote**, venues at **$99 / $149 / $249 per location per month**, and a separate **$199 one-time venue registration/setup fee**.

The brief lists three customer segments but asks for four buckets. This spec interprets the fourth as **setup/onboarding**, separating one-time work from recurring venue access. Grocery belongs with recurring venues, rather than receiving its own industry surcharge. This interpretation is a proposal for approval.

All dollar amounts are USD before applicable tax. Proposed prices, ranges, limits, effort estimates, and validation thresholds below are **design decisions, not measured willingness to pay or cost forecasts**. Ranges are internal testing/quoting guidance, not additional public price choices. Existing research is historical evidence, not a fresh verification of competitor prices.

This document authorizes no implementation or customer commitments. Do not change `functions/lib/pricing.js`, marketing price figures in `src/content/*`, checkout purchase types, or corporate quote flows under this deliverable.

## Evidence and reconciliation

| Source | Relevant finding in the existing research | How v3 uses it |
|---|---|---|
| [pricing.md, §§1, 4, 6](pricing.md) | Restaurant marketing-tool sweet spot described as $79–$129/month; initial recommendation $79 annual-equivalent or $99 monthly; predictable bills preferred | Keep venue entry at $99; avoid photo overages and hardware leasing |
| [pricing-v2.md, Line 1](pricing-v2.md#line-1--per-event-rental) | Software-on-tablet is cheaper to deliver than attended rentals; proposed $399/$749/$1,299 packages included prints and service; listed attended comparables start around $475–$619 | Treat rental figures as context only. They do not establish demand for a browser-only pass at rental prices |
| [pricing-v2.md, Lines 2–3](pricing-v2.md) | Restaurant recommendation $99/$149/$199; grocery recommendation $399/$699/$1,499 has explicitly weak comparable evidence | Retain accessible restaurant entry/middle; remove grocery-specific ladder until service value is proven |
| [competitors.md, Competitor Profiles](competitors.md#competitor-profiles) | Historical Snappic $29/event; LumaBooth $18–$20/month; BuzzyBooth $69/$129/$179/$500 monthly; Snapbar and Movebooth use enterprise quotes | Anchor personal to software, venues to venue-native software, and corporate to a scoped quote rather than an invented enterprise market average |
| [pricing-tier-psychology.md, Annual prepay recommendation](pricing-tier-psychology.md#annual-prepay-recommendation) | Two-month-free annual structure; proposed $99/$199/$399 ladder; extra-device recommendation $59–$79/month | Use annual billing at ten monthly payments; choose $69 extra-device anchor; do not adopt premium spacing without enough real value |
| [pricing-v2.md, Line 4](pricing-v2.md#line-4--setup--hardware) and [competitors.md, BarSelfie](competitors.md#barselfie-sharpe-tools) | Proposed $199 install and $399 hardware kit; historical BarSelfie $351.50 setup | Charge for defined onboarding labor separately from hardware ownership |

The psychology research supports testing a clear three-option table. Its claimed conversion lifts, middle-tier selection rates, and decoy effects are **UNPROVEN for our4cuts**. Use “Recommended” for an intended fit; use “Most popular” only after actual sales establish it. Each tier must earn its price with useful scope, not serve as an unusable decoy.

### Current catalog baseline

[functions/lib/pricing.js](../../functions/lib/pricing.js) currently defines $49 for a 72-hour event, $15 cover-file, $50 cover-design, and $20 extra-week add-ons; venues are $99/$149/$249 monthly or $990/$1,490/$2,490 annually, with $500/$1,000 setup kits and $100 express shipping. Those are observed catalog values, not approved v3 entitlements.

V3 keeps those venue subscription amounts while clarifying what earns each tier. It proposes new personal bundles and replaces ambiguous mandatory kit pricing with explicit service onboarding plus optional hardware. Existing kit contents/costs must be reconciled before any future migration; no automatic repricing or rebilling of existing customers.

## Bucket 1: personal events, three self-serve tiers

Birthdays, showers, weddings, and other private celebrations use one-time payment with no renewal. All proposed tiers include the shared browser booth, digital strips/downloads, standard frame library, event public board and host moderation. Host supplies a supported camera device, stand, power, and internet. No printer, physical booth, shipping, attendant, or staffed event support is included.

| Tier | Exact proposed price | Internal test range | Capture window | Additional entitlement and buyer fit |
|---|---:|---:|---|---|
| Party | $49/event | $39–$59 | 72 hours | Standard frames, host title/date; simple birthday or shower |
| Celebration (recommended) | $79/event | $69–$99 | 72 hours | Party plus one host-uploaded cover asset and editable preset styling; polished celebration without design labor |
| Wedding Weekend | $129/event | $109–$149 | 10 consecutive days | Celebration plus a coordinated preset cover/frame set and longer access for rehearsal through post-wedding gatherings |

Prices buy convenience and duration, not different prices for the same birthday versus wedding. Any personal customer may choose any tier. Capture is unmetered during the purchased window, with no automatic usage charges. Define abusive automated traffic handling separately before launch.

**Why these numbers:** $49 retains the existing pass anchor. $79 bundles personalization for a $30 uplift over Party. $129 buys coordinated presets and extended time for a further $50. These are packaging hypotheses: current catalog arithmetic is $64 for base plus cover-file and $84 with the extra week, so the proposed $79 and $129 bundles need visible value beyond simply renaming those add-ons. Historical $29/event software in [competitors.md](competitors.md#snappic--operator-favorite) supplies a low software anchor; the much higher rental prices in [v2 Line 1](pricing-v2.md#line-1--per-event-rental) include materially different service.

Proposed optional human cover design: **$50 per design**, internal range **$50–$100**, one revision; retains the current catalog anchor. Never bundle unlimited design labor into a self-serve tier. A **$20 extra week**, internal range **$15–$30**, can remain available on any tier, but Wedding Weekend must offer the coordinated preset assets to justify buying it over extending a cheaper pass.

**Retention proposal, pending technical review:** capture closes at the stated end time; gallery viewing/downloads remain available for 30 days afterward, then event media is eligible for deletion. Show a clear export deadline and reminders. This is not current behavior: [venue-vs-event.md](../reference/venue-vs-event.md#config-matrix) documents event expiry and cron purge. Separate capture and download deadlines need approval and implementation before selling this promise. If infeasible, revise entitlements before launch rather than implying post-expiry access.

## Bucket 2: corporate events, anchor plus request a quote

Publish **“Corporate events starting at $299. Request a quote.”** Use a short scoped offer instead of three corporate checkout cards. Corporate parties and activations qualify by organizational service needs; an ordinary private party does not become corporate-priced because of its guest count.

| Scope | Proposed quote guidance | Boundaries |
|---|---:|---|
| Base corporate package | $299 exact minimum; test anchor $249–$399 | One event, one booth device, 72-hour capture window, one supplied-brand cover/frame adaptation, one revision, one remote preflight session up to 30 minutes, digital gallery and post-event usage summary |
| Expanded activation | $599–$999/event | Indicative total for additional devices, additional creative variants or extended campaign dates; itemize agreed quantities and service time |
| Multi-site or bespoke campaign | $1,000–$2,500+ total | Discovery required; integration, staffing, hardware, travel, print and unusual support requirements priced separately after feasibility review |

The $299 base is a **proposed labor-inclusive floor**, not a competitor-derived market average. It is $170 above the $129 personal top tier to cover brand adaptation, preflight, reporting and procurement coordination. Validate that contribution against tracked labor before accepting it. [Competitors.md, Snapbar and Movebooth](competitors.md#snapbar-incl-selfie-station) supports the quote-led sales motion, not these exact dollar amounts. [V2 Line 1](pricing-v2.md#line-1--per-event-rental) supports the distinction between digital delivery and attended rental services.

A quote should specify dates, locations, device count, creative assets/revisions, desired outcome, delivery/reporting, support hours and time zone, retention, hardware needs, tax and payment terms. Proposed payment: 50% on booking, balance before activation; specify cancellation and rescheduling terms in the written agreement. Do not offer unlimited design, guaranteed uptime, or live on-site support at the base price.

**Important product constraint:** corporate is a commercial segment, not a new tenant type. Under [the canonical model](../reference/venue-vs-event.md#config-matrix), events have a public board and no contact capture. The base quote must disclose that board visibility and exclude lead collection. A private activation or consented lead-capture requirement needs a separate approved product design; do not solve it by silently converting an event to a venue. POS/CRM integration is also excluded until feasibility and delivery are established.

## Bucket 3: venues, recurring per location

Restaurants, cafés and grocery stores choose the same ladder by device and service needs. Registration/setup is charged separately in bucket 4. Every venue has private admin moderation, venue branding, consent-aware contact handling where enabled, and no public photo wall, consistent with [venue-vs-event.md](../reference/venue-vs-event.md#config-matrix).

| Tier | Exact monthly | Internal monthly test range | Annual charge (effective/month) | Proposed included scope |
|---|---:|---:|---:|---|
| Light | $99/location | $79–$119 | $990 ($82.50) | One device, one active branded frame, private gallery/admin, basic capture counts |
| Standard (recommended) | $149/location | $129–$179 | $1,490 (about $124.17) | One device, three active branded frames, self-serve seasonal presets, consent-aware contact CSV export and monthly usage summary |
| Plus | $249/location | $199–$299 | $2,490 ($207.50) | Two devices at the same location, six active branded frames, scheduled rotations, device-level usage summary, priority next-business-day support |

Annual figures are derived as **10 × monthly**, a 16.67% discount against 12 monthly payments. Charge the full annual amount up front and label effective monthly figures as equivalents. Offer monthly cancellation before the next renewal; annual stops at term end. Define refund terms before sale. Setup is paid once and is not discounted by annual billing.

**Rationale:** $99 fits the entry recommendation in [v1](pricing.md#recommendation) and [v2 Line 2](pricing-v2.md#line-2--restaurant-subscription). $149 matches v2 Dining and sits near the historical BuzzyBooth $129/$179 band in [competitors.md](competitors.md#buzzybooth--closest-direct-competitor). $249 requires the second device and operational conveniences to justify the premium. It remains a higher-value hypothesis, not a proven grocery willingness-to-pay result. Retaining the catalog ladder avoids adopting the psychology paper's $399 tier solely for anchoring.

Proposed extra active device: **$69/month**, internal test range **$59–$79**, same location only; annual **$690** (derived at ten monthly payments). This follows the [psychology paper's extra-device band](pricing-tier-psychology.md#validation-of-99--199--399--3949-add-on). Light plus a device is $168; Standard plus a device is $218; Plus at $249 must justify its remaining $31 through rotations, reporting and support. A new physical location needs its own subscription and setup. Do not conflate device count with location count or promise a central multi-location dashboard before it exists.

Photos are not metered for billing. Venue media does not inherit personal-event deletion deadlines: current architecture says it does not auto-expire. Any future storage policy needs its own explicit product decision. Exclude human monthly design work, SMS sending, printers/consumables and POS/CRM integrations from the base subscription; consented CSV export is the initial bridge, not a claim of automatic CRM enrollment.

## Bucket 4: one-time venue registration/setup

Charge **$199 per new location**, internal test range **$149–$299**, on the first invoice in addition to subscription. This is a service fee, including account/slug configuration, one supplied-brand frame adaptation with one revision, device preflight, a remote staff walkthrough up to 30 minutes, and a printable QR/setup sheet. Call it “Registration & setup” and describe the work; avoid an unexplained administrative surcharge.

[V2 Line 4](pricing-v2.md#line-4--setup--hardware) proposes $199 for white-glove installation and free BYO onboarding. V3 deliberately changes that to paid, bounded remote onboarding with a lower-friction BYO hardware path. The historical [BarSelfie setup fee](competitors.md#barselfie-sharpe-tools) is context for charging upfront, not proof that customers will accept this service scope.

| Optional item | Exact proposed anchor | Internal range | Scope |
|---|---:|---:|---|
| Purchased starter hardware kit | $499/kit | $399–$599 | Supported refurbished tablet, stand, light and cable, subject to a costed bill of materials and availability; customer owns it |
| Local on-site installation | $199/location | $199–$399 | Separate from remote setup; one scheduled visit up to 90 minutes within an agreed service area; travel quoted outside it |

The proposed $499 kit leaves a **$119 arithmetic spread** against v1's historical estimated $380 hardware cost ([pricing.md, §3](pricing.md#3-hardware-models)), before shipping, labor, warranty and returns. This is not a verified present-day margin. Obtain fresh supplier costs before approving it. Do not represent the service fee as including hardware, and do not promise the historical $399 kit economics today.

Proposed first invoices before tax, showing arithmetic:

- BYO Light monthly: $199 + $99 = **$298**; then $99/month.
- BYO Standard annual: $199 + $1,490 = **$1,689**; then $1,490/year.
- Plus monthly with one kit: $199 + $249 + $499 = **$947**; then $249/month.
- Add local installation to that Plus invoice: $947 + $199 = **$1,146**.

Personal self-serve events have no setup fee. Corporate onboarding is included in the scoped quote; do not add venue registration automatically. Do not charge setup again on renewal or a same-location plan upgrade. Replacement hardware is a separate purchase.

## Quick wins with high perceived value

These are recommendations, not assertions that the feature is missing or shipped. Effort bands are unverified planning estimates for one developer after inspecting the shared booth/admin code: S = up to two working days, M = three to five. Validate existing coverage before building. Design and QA are included in the intent of each estimate; cross-device findings may expand it.

| Priority / idea | Proposed scope and effort | Why it can earn its cost | Packaging and validation |
|---|---|---|---|
| 1. Matching occasion/seasonal preset packs | S per small curated pack; reusable portrait frame/cover templates, no bespoke art per customer | Makes personalization visible immediately; follows the aesthetic gap in [competitors.md](competitors.md#the-gap--where-the-wedge-lives) | Celebration/Wedding and Standard; measure preset adoption and paid upgrade interest |
| 2. Downloadable QR welcome sign | S; generate a branded print-ready sheet from existing slug/name | Helps hosts and staff explain the booth without another operator visit | All tiers/setup; measure successful first captures and setup-related support requests |
| 3. Event-ready preflight checklist | S; preview cover/frame, camera permission, test capture/download, network check | Avoids preventable day-of-event friction without promising staffed support | Personal and corporate; measure completion and failed first-capture reports |
| 4. Clear end-date and export reminders | M; reuse available email delivery, show capture/download deadlines; requires retention decision above | Reduces lost-photo surprises and support burden | Events; measure export completion and expiry complaints; verify delivery before promising reminders |
| 5. Lightweight venue usage digest | M; counts from existing session data, previous-period comparison, no revenue attribution | Makes recurring value visible without building a full analytics product | Standard/Plus; measure report engagement and renewal objections |
| 6. Seasonal frame scheduling | M if existing frame configuration supports it; time-zone-aware start/end with fallback | Keeps an always-on booth fresh without weekly staff work | Plus; measure scheduled rotations used and manual frame-change requests |

Prioritize presets, QR signage and preflight before more automation. Preserve portrait photo slots and frame transparency under project frame rules. Keep reminders and venue reports free of guest photo/contact attachments by default. Use aggregate counts instead of inventing ROI or claiming shares equal new customers.

Defer AI effects, native printer support, full CRM/POS writes, multi-location dashboards and staffed always-on support. [Competitors.md](competitors.md#implications-for-our4cuts) identifies integrations as strategic, but their API dependencies and support work make them a separate investment rather than a cheap prerequisite for these prices.

## Approval decisions and validation

Approve or revise the four-bucket interpretation, personal bundle differentiation, corporate $299 minimum/scope, venue entitlements at the retained prices, setup versus hardware separation, and retention/support promises as one coherent offer. All proposed entitlements need an implementation inventory before public sale. Existing customer terms remain subject to explicit migration and notice decisions in later work.

The proposed validation is exploratory and **UNPROVEN**, not a claim that interviews establish conversion lift:

1. Use static offer sheets with the exact prices and included/excluded scope. Proposed discovery targets: five personal hosts, three corporate buyers and five venue operators, including a café and grocery operator. Record segment, chosen option, objections, acceptable range and expected service. No live price edits required.
2. Ask corporate and setup prospects about concrete upcoming work. Log expected labor against each quoted package. Proposed economic threshold: at least 70% contribution after direct delivery/support cost for software/service offers; evaluate hardware separately using landed costs and return reserve. This is an internal target, not an observed margin.
3. Compare each new bundle against existing add-on arithmetic. If buyers cannot explain why they would pay $79 or $129, revise benefits or price before implementation. If Plus cannot earn the $31 premium over Standard plus a device, revise its scope.
4. Preregister any later conversion experiment's hypothesis, control, primary metric, sample-size method and stopping rule before exposure. Report uncertainty and null results; do not claim the psychology paper predicts a lift here.

After numbers are approved, separate implementation work must reconcile the authoritative catalog, localized marketing and checkout totals; inventory/build the tier entitlements; design the corporate quote handling and any purchase-type branching; resolve expiry/download behavior; and define cancellation, service-area and support terms. This document neither builds those flows nor records issue status. GitHub remains the work tracker.
