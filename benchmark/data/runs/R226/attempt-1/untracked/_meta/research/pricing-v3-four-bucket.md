---
topic: our4cuts pricing v3 — four pricing buckets
status: recommendation-only
scope: proposed prices and packaging; approval required before implementation
---

# Pricing v3 — four buckets

Recommend **Personal $49 / $99 / $149 per event; Corporate starting at $499 with a quote; Venues $99 / $149 / $249 per location/month; Venue registration $199 once**, with optional hardware priced separately.

The brief lists three customer segments. This proposal interprets the fourth *pricing bucket* as **venue registration/setup and hardware**, following pricing-v2's separate setup line. Restaurants, cafés, and grocery stores share the venue subscription ladder; grocery is not a fourth customer segment. Confirm this interpretation with the numbers before implementation.

This is a decision spec, not an approved catalog or an issue-status record. No live prices, marketing figures, checkout types, or quote flows change here. All amounts are USD before applicable tax. Ranges below are internal testing/negotiation bounds, not additional public tiers or automatic discounts.

## Evidence and its limits

Use the pinned local research as historical evidence, not a claim about today's competitor prices. No live upstream checks were made. These recommendations synthesize that corpus; exact new prices, cost assumptions, feature packages, and ranges are judgments to validate.

| Reference | Relevant evidence | How it informs this proposal |
|---|---|---|
| [pricing.md, §§1–4 and recommendation](pricing.md) | Restaurant marketing-tool sweet spot $79–$129/month; ~$150 ceiling for a single discretionary tool; $79 annual-equivalent/$99 monthly; ~$380 historical kit COGS | Keep venue entry at $99; require measurable value above $149; separate hardware economics |
| [pricing-v2.md, Line 1](pricing-v2.md#line-1--per-event-rental) | Self-service rental from $399; attended examples $475–$619 for three hours; proposed $399/$749/$1,299 rental bundles | Service/rental anchors for corporate, not direct evidence that a BYO-device digital personal pass warrants hundreds of dollars |
| [pricing-v2.md, Lines 2–3](pricing-v2.md) | Restaurant $99/$149/$199; BuzzyBooth $69/$129/$179/$500; grocery $399/$699/$1,499 proposals with explicit weak-comp caveat | $149 is the SMB target; reject a grocery-specific premium based only on store size or hypothetical foot traffic |
| [pricing-v2.md, Line 4](pricing-v2.md#line-4--setup--hardware) | BYO $0, kit $399, installation $199; Toast $849 and BentoBox $1,000 setup examples | $199 registration is a deliberate change from free BYO onboarding and must buy defined work; hardware and site visits are separate |
| [pricing-tier-psychology.md, Parts 1–2 and validation](pricing-tier-psychology.md) | Three-choice framing; two months free; $99/$199/$399 hypothesis; recommended extra-device band $59–$79 | Three useful tiers and annual billing; do not treat reported conversion lifts or decoy spacing as proof of willingness to pay |
| [competitors.md, profiles and comparison table](competitors.md) | Snappic $29/$79 per event; LumaBooth $18–$20/month; Simple Booth $49–$249/month; BuzzyBooth restaurant focus; Snapbar/Movebooth quote motion | Personal prices need convenience/branding value; corporate scope belongs in a quote; venue comparisons should prioritize BuzzyBooth |
| [Current catalog](../../functions/lib/pricing.js) | $49/72h event; $15 uploaded cover, $50 cover design, $20 extra week; venues $99/$149/$249, annual 10× monthly; kits $500/$1,000 | Baseline only: proposed personal middle tier matches current $49+$50; retain venue ladder rather than introduce an unsupported increase |

Earlier research conflicts: v1 favors one tier, v2 splits restaurant and grocery, and tier psychology argues for $99/$199/$399. Choose three venue tiers because the brief requires them, keep the current $99/$149/$249 ladder, and consolidate recurring buyers. The $249 tier must earn its premium through service and reporting; pricing psychology alone cannot justify $399. Warm relationships support lower acquisition cost, not an entitlement to charge more (v2 Line 2).

## Bucket 1 — Personal events: three self-serve packages

Birthdays, showers, and weddings use the same packages. A wedding label alone does not raise the price. Customer supplies the compatible device, internet, stand, and lighting. No printer, consumables, delivery, attendant, or equipment rental is included.

| Tier | Exact recommendation | Internal range | Proposed package |
|---|---:|---:|---|
| Party | $49 once | $39–$59 | One event/slug, 72-hour capture window, standard frame library, digital strips/QR sharing and event board |
| Signature — recommended | $99 once | $89–$119 | Party + one custom cover design, one revision; host submits assets through a self-serve order |
| Weekend | $149 once | $129–$179 | Signature + seven additional days (10 days total), two cover variants in total, one consolidated revision round |

Self-serve describes purchase and host setup; Signature/Weekend design fulfillment is asynchronous human work with a proposed three-business-day lead time after complete assets. Reject rush orders or quote them separately rather than promise unlimited design. Standard capture limits and the sharing experience remain consistent across tiers; prices buy branding/time, not a degraded entry experience.

**Rationale:** $49 retains the current pass and sits above the historical $29 operator event license while staying far below physical-rental bundles. $99 equals the current pass plus $50 design add-on. Weekend's $50 step over Signature buys $20 worth of existing time-extension value plus a proposed $30 second-cover premium. The $149 package is a new bundle judgment, not a competitor-verified price. It must be tested against customers simply buying Signature plus an extension.

Proposed à la carte anchors: uploaded cover **$15** (test $10–$20), designed cover **$50** (test $40–$75), extra seven days **$20** (test $15–$30). Do not charge again for an inclusion already bundled. A Weekend-equivalent à la carte order must not cost less than the bundle; settle second-cover pricing before implementation.

Capture closes at the package end. Recommend a clearly disclosed **seven-day download grace period** with no new captures, then scheduled deletion. This is a proposed retention change, not current behavior: engineering must distinguish capture expiry from download/purge timing before it can be promised. Hosts should receive expiry reminders and an export option. Do not imply permanent wedding archives.

## Bucket 2 — Corporate events: starting at $499, request a quote

Public anchor: **“Corporate events starting at $499. Request a quote.”** Every corporate party, sponsored activation, and business campaign receives a scoped quote, including the minimum package. No self-serve corporate checkout is proposed here.

| Scope | Recommended quote anchor | Internal planning range | Boundary |
|---|---:|---:|---|
| Single corporate party | $499 | $499–$749 | One event, one location/device, 72h capture, one branded cover, one revision, remote setup call and pre-event test |
| Branded activation | $999 | $750–$1,499 | One location, up to seven capture days, two cover variants, remote rehearsal, post-event aggregate capture summary |
| Multi-site / extended campaign | $1,999 starting quote | $1,500–$3,000+ | Explicit device/site/date schedule and creative deliverables; no implied unlimited sites, staffing, or integrations |

These are scoping examples, not three public self-serve corporate tiers. $499 is an actual minimum for the defined digital package, not a teaser that requires hardware. The $1,500 lower campaign bound applies only to a reduced scope agreed in the quote. Hardware, shipping, site labor, printing, travel, custom development, and taxes are separately itemized if requested. Never sell unspecified services inside a “starting at” amount.

**Rationale:** pricing-v2's $399 self-service rental and $475–$619 attended examples show the buyer's event-budget context; Snapbar/Movebooth support a quote-led motion (competitors.md). Neither establishes a $499 digital-software market price. The proposed premium over Personal pays for managed coordination, testing, and scoped creative; it is a low-confidence hypothesis. Sell the $999/$1,999 examples only when their extra work is real.

Quote intake should collect company/contact, date/time zone, duration, locations/concurrent devices, branding assets/deadline, hardware/print needs, reporting, support hours, and data/privacy requirements. Quote states deliverables, revision cap, exclusions, tax/shipping, payment/cancellation terms, and validity (recommend 14 days). These are future requirements, not a flow built in this change.

Architecture constraint: [venue vs event](../reference/venue-vs-event.md) says events have **no contact capture**, while venues have a consent gate. Corporate events initially retain event behavior, including disclosed public-board visibility. Do not promise lead capture, private galleries, CRM sync, or consented contact exports with the $499 anchor. A campaign needing those capabilities requires separate product/privacy design and explicit scope; calling it corporate does not add a database type or bypass consent rules.

## Bucket 3 — Venues: three monthly subscriptions

Restaurants, cafés, grocery stores, and other recurring installs choose by required service, not industry label. Each subscription covers **one physical location and one concurrently active booth device**. No per-photo billing or print revenue share. “Digital captures included” must remain subject to a published operational policy; no unmeasured unlimited-storage promise.

| Plan | Monthly | Internal monthly range | Annual prepaid | Proposed inclusion / upgrade reason |
|---|---:|---:|---:|---|
| Light | $99 | $79–$119 | $990/year ($82.50/mo equivalent) | Shared booth, one branded frame, private admin moderation, existing venue consent experience; standard email support |
| Standard — recommended | $149 | $129–$179 | $1,490/year (~$124.17/mo equivalent) | Light + three active branded frames, quarterly template refresh, monthly aggregate usage summary |
| Plus | $249 | $199–$299 | $2,490/year ($207.50/mo equivalent) | Standard + six active frames, monthly template refresh, quarterly review, priority remote support |

Annual = 10 monthly payments: **two months free / 16.67% saving**, billed upfront, not monthly. Offer month-to-month without an early-termination fee; cancellation stops the next renewal. Annual refund and post-cancellation data/export terms need explicit approval before sale. Setup is charged separately on either billing schedule.

Support proposal: Light/Standard response within two business days; Plus within one business day, during published business hours. No uptime SLA, 24/7 attendant, unlimited custom creative, SMS delivery, or POS integration is bundled. Template refresh means applying supplied logo/text to existing art, one revision, not commissioned artwork. The new reporting/service inclusions are proposed entitlements, not a statement that automation already exists.

**Rationale:** $99 entry matches the current catalog and v1's monthly anchor. $149 falls near the strongest restaurant comparables (v2 BuzzyBooth $129/$179). $249 preserves today's premium amount but exceeds v1's discretionary-tool ceiling, so sell it on demonstrable service value. Reject v2's $399 grocery floor: assumed store traffic is not measured booth engagement, and chain-level Bazaarvoice comparisons cannot justify per-store pricing. A grocery with basic needs can buy Light; a complex chain gets a scoped agreement.

Extra concurrent device at the **same location: $69/month** (test $59–$79), or $690/year under annual prepay, following tier-psychology's extra-device recommendation. Another location needs its own subscription and setup; a second device is not a second location license. No volume discount is assumed; quote chains only after support/device costs are understood. These device rules require later enforcement and are not live entitlements.

## Bucket 4 — Venue registration/setup and optional hardware

| Item | Exact recommendation | Internal range | Scope / rationale |
|---|---:|---:|---|
| Registration/setup | $199 once per new location | $149–$299 | Slug/branding configuration, first template frame using supplied assets, device-readiness checklist, one 30-minute remote staff handoff and test; same fee across plans |
| Optional basic kit | $500 once | $449–$599 | Proposed compatible refurbished tablet, stand/light/cables, configured before dispatch; validate an actual SKU/BOM and warranty first |
| Optional premium kit | $1,000 once | $899–$1,199 | Proposed upgraded tablet/stand and assembly; requires a distinct approved BOM, not simply a higher markup on basic |
| Optional local on-site installation | $199 once | $199–$399 | One location, up to 90 minutes, only within an agreed service radius; travel or additional work quoted separately |

Registration is a service fee, not an account-creation toll or hardware deposit. BYO-device customers pay $199 for the defined onboarding work but do not buy a kit. Setup includes the first frame even on Standard/Plus; their recurring refresh allowance begins after onboarding. Additional devices at an existing location do not trigger another full location-registration fee; exceptional configuration work is quoted explicitly.

The $199 service anchor comes from v2's installation recommendation, adapted to remote onboarding; willingness to pay for this change from free BYO setup remains unproven. Toast/BentoBox setup figures are context, not evidence that our smaller service is equivalent. Recommend refunding an unfulfilled setup if device-readiness fails before configuration; final fulfillment/refund terms need approval.

Hardware anchors retain current $500/$1,000 kit prices, but the listed contents above are proposals. v1's ~$380 historical basic COGS would leave $120 (24%) at $500 **before** fulfillment, shipping, returns, and support; its $399 kit recommendation leaves only $19 (~4.8%). Obtain costs before selling either kit. If premium hardware cannot justify $1,000, remove that option. Standard shipping is quoted at cost; retain **$100 express** only as a proposed surcharge (test $75–$150) once delivery costs and feasibility are confirmed. No printer/consumables are included.

Illustrative Standard totals, excluding tax/shipping: BYO monthly first bill **$348 = $199 + $149**, then $149/month. With basic kit, first bill **$848 = $199 + $500 + $149**. Annual BYO first bill **$1,689 = $199 + $1,490**; annual plus basic kit **$2,189**. Setup and hardware are separate from annual subscription savings.

## Quick wins with high perceived value

Effort estimates are engineering hypotheses for a contributor familiar with the code, including basic verification; inspect existing capabilities before building. None are implemented by this document. Existing foundations are the shared booth, frame assignments, boards, moderation, and expiry described in the canonical architecture doc.

| Priority | Idea | Estimated effort | Buyer value / pricing connection | Boundary and validation |
|---|---|---|---|---|
| 1 | Downloadable branded QR table-tent / event sign | 0.5–1 day | Turns an existing slug into a physical invitation; helps every package without new capture tech | Reuse logo/URL; check print contrast, QR scan, and mobile destination |
| 2 | One-click birthday, shower, wedding, café, grocery frame presets | 1–2 days plus design | Korean four-cut aesthetic is the strongest low-engineering wedge in competitors.md; improves Personal and venue onboarding | Use shared frame system; preserve portrait slots, 1080×1920 RGBA and transparent holes per project rules; test on iPad |
| 3 | Host/staff rehearsal checklist with a test capture | 0.5–1 day | Reduces event anxiety and onboarding support; makes setup fee tangible | Test camera permission, connection, QR download and lighting; avoid promising offline capture |
| 4 | Expiry reminder with a host download link | 1–2 days if notification plumbing exists; otherwise re-estimate | Protects personal memories, supports honest time-boxed pricing | Separate capture/download expiry first; verify recipient authorization and deletion timing; bulk ZIP export is separate work |
| 5 | Monthly aggregate usage email, initially manual | 0.5–1 day for a repeatable report; automation 1–3 days after data audit | Gives Standard/Plus a visible recurring outcome without a dashboard rebuild | Count successful captures, label the period; do not equate captures with unique guests, reach, or revenue |
| 6 | Seasonal frame selection and a staff swap guide | 0.5–1 day plus art | Makes recurring refresh benefits visible without building a scheduler | Manual fulfillment first; do not advertise automatic rotation until implemented |

Do not label AI retouching, SMS campaigns, POS/CRM integrations, automatic rotation, multi-location dashboards, lead capture for events, hardware rental logistics, or print fulfillment as quick wins. Their dependencies and ongoing support costs exceed a small packaging improvement. Contact exports, if later offered, must respect venue consent and authorization; photo access never implies marketing permission.

## Economics, validation, and approval decisions

Planning assumptions (not measured costs): fully loaded fulfillment labor $40/hour; payment processing modeled as 3% + $0.30 per transaction. At $49, assuming $2 variable infrastructure/support leaves about $45.23 before fixed costs/acquisition. At $99, one 30-minute cover job plus $2 variable cost leaves about $73.73. At $149, one hour total creative work plus $3 variable cost leaves about $101.23. Revision caps are necessary; reprice if observed fulfillment is slower.

At $499 corporate, cap included coordination/creative at four hours: $160 labor + $14.97 percentage fee + $0.30 fixed fee + $10 assumed infrastructure leaves ~$313.73 before fixed costs/acquisition. This is a planning contribution, not a measured gross margin or profitability claim. Quote additional services by scope; decline work that cannot fit the budget.

For venues, a provisional 80% recurring contribution target allows total direct recurring costs of $19.80 / $29.80 / $49.80 per month. Processing alone consumes ~$3.27 / $4.77 / $7.77, leaving ~$16.53 / $25.03 / $42.03 for infrastructure, refresh labor, and support. Plus's monthly refresh and quarterly review must fit roughly one labor hour/month *before* infrastructure; if they do not, narrow service scope or revisit price. Registration cannot subsidize recurring losses indefinitely.

After approval, validate with scoped interviews/paid pilots before broad rollout: 5–10 personal buyers across occasion types, 3–5 corporate planners, and at least three venue operators including a café/restaurant and grocery. Present exact inclusions and first-bill totals, ask what they would buy, and record objections, delivery hours, actual usage, and willingness to renew. Small samples are directional, not statistically conclusive conversion tests. Use “Recommended,” not “Most Popular,” until sales data supports popularity. Do not launch pricing-page tests or contact buyers as part of this document task.

Decisions for sign-off:

- Confirm setup/hardware as bucket four and approve Personal $49/$99/$149, Corporate $499 minimum, Venues $99/$149/$249, and $199 location registration, with the stated internal ranges.
- Confirm personal branding/time boundaries, download grace proposal, public-board disclosure, corporate data exclusions, annual terms, and support/creative caps.
- Validate setup willingness to pay, actual kit BOM/fulfillment economics, and recurring service costs. Corporate and premium-service prices have lower confidence than the retained venue entry/middle anchors.
- Approve which proposed entitlements must exist before packages can be sold. Later implementation issues should separately cover catalog/checkout/annual-device billing, corporate quote intake, localized marketing, retention/export, and feature fulfillment. Those changes and issue creation are outside this deliverable.

Approval of this research does not itself change a Stripe amount, publish a price, migrate a tenant type, or authorize deployment.
