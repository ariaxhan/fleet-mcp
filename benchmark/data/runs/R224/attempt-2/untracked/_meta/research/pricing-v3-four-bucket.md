---
topic: pricing v3 — four commercial buckets
date: 2026-12-15
status: recommendation-only
scope: personal events, corporate events, venue subscriptions, venue registration/setup
---

# Pricing v3 — four buckets

Recommend **personal events at $49 / $79 / $129**, **corporate events starting at $299 with a quote**, and **venues at $99 / $149 / $249 per location/month plus $199 registration/setup**. All amounts below are USD, before applicable taxes.

The request names three customer groups. This spec treats venue registration/setup as the fourth commercial bucket: (1) personal events, (2) corporate events, (3) recurring venue software, (4) one-time venue onboarding. Setup is a separate charge, not a fourth customer segment or a fourth subscription tier. Restaurants, cafés, and grocery stores use the same venue ladder.

These are proposed prices and package boundaries for approval, not live offers. No price catalog, marketing copy, checkout branching, or quote flow changes belong to this deliverable. Existing research remains historical evidence; this proposal would replace its conflicting recommendations only after approval.

## Evidence and confidence

This recommendation synthesizes the pinned repository research; no live upstream services were contacted. Competitor amounts are **May 2026 research snapshots**, not newly verified December prices. Proposed ranges are our testing hypotheses, not measured willingness-to-pay or competitor quotes.

| Ref | Existing source and relevant section | What it supports / limitation |
|---|---|---|
| R1 | [pricing.md](pricing.md), §§1–6 and Recommendation | Restaurant $79–$129 sweet spot; predictable per-location billing; BYO vs hardware economics; ~$380 estimated kit COGS. Original recommendation was one tier, not three. |
| R2 | [pricing-v2.md](pricing-v2.md), Line 1 | $399 self-service rental and $475–$619 low-end attended anchors; $50–$150 custom-branding add-ons. These include different service/hardware assumptions from a web pass. |
| R3 | [pricing-v2.md](pricing-v2.md), Lines 2–3 | Restaurant $99/$149/$199; BuzzyBooth $69/$129/$179; grocery $399+ hypothesis, explicitly weak comparable evidence. Warm relationships improve conversion, not proven price power. |
| R4 | [pricing-v2.md](pricing-v2.md), Line 4 | $0 BYO onboarding, $399 kit, $199 local install; Toast $849 and BentoBox $1,000 onboarding anchors. |
| R5 | [pricing-tier-psychology.md](pricing-tier-psychology.md), Annual prepay, Validation, and Open opinionated improvements | Three options, annual billing at ten monthly payments, $59–$79 extra-device band. $99/$199/$399 ladder is a hypothesis; psychology alone does not establish product value. |
| R6 | [competitors.md](competitors.md), Competitor Profiles and Implications | Snappic $29/event; LumaBooth $18–$20/month; BuzzyBooth $69–$500/month; BarSelfie $351.50 setup; Snapbar/Movebooth quote-led activations. Software and staffed rentals are distinct comparisons. |
| P1 | [Current catalog](../../functions/lib/pricing.js) | Baseline: $49/72h event; $15 file, $50 design, $20 extra week; venue $99/$149/$249, annual ten monthly payments; optional $500/$1,000 kits. Read-only comparison, not market research. |
| P2 | [Venue vs event model](../reference/venue-vs-event.md) | Events have public boards and no contact capture; venues have private admin galleries and consent-based contacts. Commercial segmentation must preserve these boundaries until separately implemented. |

Reported conversion lifts, compromise-effect percentages, and traffic estimates in the older documents are not forecasts for our4cuts. Use three real packages and a “Recommended” middle option; do not claim “Most Popular” without observed sales.

## 1. Personal events — three self-serve tiers

Birthdays, showers, and weddings buy a time-boxed digital booth on their own compatible device. A wedding does not automatically require a quote. Every tier includes the shared capture experience, digital downloads, the event public board with host moderation, and self-setup instructions. No hardware, prints, attendant, travel, lead capture, or live event staffing is included.

| Tier | Exact proposed one-time price | Price test range | Included package / upgrade reason |
|---|---:|---:|---|
| Party | **$49** | $39–$59 | 72-hour capture window; standard frame library; standard event landing page and board. |
| Signature — recommended | **$79** | $69–$99 | Party + application of one customer-supplied, production-ready cover/frame design; personalized event title and welcome text. Same 72-hour capture window. |
| Keepsake | **$129** | $119–$149 | Signature + one original cover/frame design by us, one consolidated revision, and seven additional capture days (ten days total). |

All packages cover one named event and one active booth device; guest viewing/downloading on phones does not count as a booth device. No per-photo billing or surprise overages. A future fair-use policy must define technical capacity before these packages are advertised as unlimited.

**Rationale.** $49 preserves the current digital-pass entry (P1), sits above Snappic's historical $29 event license (R6), and stays far below hardware rental prices (R2). Signature's $30 premium buys visible personalization without requiring original design labor. Keepsake's $50 step funds bounded design work; the historical $50 design add-on and $50–$150 branding band support testing it (P1, R2). Compared with purchasing all current event options ($49 base + $15 file + $50 design + $20 extension = **$134**), the proposed $129 bundle saves **$5**. Packages should sell on clarity and outcome rather than a large discount claim.

Keep the **+$20 seven-day extension** as the sole optional time add-on; apply it once per event, including Keepsake (maximum 17 days total). Do not create a separate add-on maze or allow an extension to cover unrelated events. Original design is not an instant service: require assets five business days before the event and return the first proof within two business days. Late design requests require scope review; do not promise rush delivery at checkout.

The capture window starts at the host-selected event start time, not purchase time. Test/setup previews must not consume it. Capture duration is distinct from photo retention: this proposal does not promise ten-day or permanent storage. Existing expiry/purge behavior must be reviewed before publishing a download deadline, and any retention extension requires separate implementation approval (P2).

**Economics assumption:** cap Keepsake design work at 45 minutes including revision. At an assumed $40/hour internal labor cost that is $30, leaving $99 before payment, infrastructure, and support costs. Measure actual labor; if it exceeds the cap, simplify the design service or test the upper range. This is contribution math, not a measured margin.

## 2. Corporate events — starting at $299, request a quote

Corporate parties and brand activations use a quote-led offer because branding approvals, device counts, support, procurement, and campaign requirements vary. The **published anchor should be “Corporate events starting at $299 — Request a quote.”** Do not present $299 as an all-inclusive activation price.

| Scope | Exact recommendation | Planning range | Boundaries |
|---|---:|---:|---|
| Standard corporate digital event | **$299 starting price** | $299–$499 | One event, one active device, 72 hours, one branded frame from supplied assets, one revision, 30-minute remote kickoff, standard digital gallery and moderation. |
| Custom activation | **Quote required; target minimum $749** | $749–$1,499 | Example planning envelope: up to three active devices at one event, up to three frame variants, one remote rehearsal. Confirm feasibility and staffing before contracting. |
| Multi-site, multi-day campaign, staffed or integrated activation | **Individually quoted** | $1,500–$5,000+ | Estimate labor, hardware/vendors, travel, support coverage, and technical scope separately. No fixed ceiling or delivery promise. |

Only $299 is a proposed public starting anchor. The other numbers guide scoping; they are not selectable checkout SKUs. A qualifying standard event must actually be purchasable at $299 without mandatory hidden service fees. Taxes and optional third-party costs must be explicit in the quote.

**Rationale.** R6 supports a quote motion through Snapbar and Movebooth, but provides no reliable comparable corporate package price. R2's $749 day rental is an adjacent anchor for heavier service, not proof of corporate willingness-to-pay. **The $299 anchor and corporate ranges are low-confidence recommendations**, chosen to separate business service from $129 personal self-service while leaving room for scoped labor. At an assumed two hours of service at $40/hour, $299 leaves $219 before other costs; specialized build work cannot fit inside this allowance.

A quote should collect event dates/time zone, locations, simultaneous devices, audience size, brand assets/revisions, required downloads/gallery visibility, support hours, hardware/printing, procurement deadlines, and any data/integration requests. Quote validity: 14 days; service scope and total require written acceptance before payment. Recommend full prepayment for the $299 standard package and a 50% booking payment / balance seven days before the event for custom work; cancellation/rescheduling terms need approval before launch.

**Product boundary:** corporate is a commercial segment, not an existing third tenant type. Standard corporate events retain event behavior: public board and no guest contact capture (P2). Private galleries, contact capture, CRM exports, SSO, and service-level guarantees are scope requests requiring feasibility review and separate implementation; they are not included benefits. A quote cannot silently turn an event into a venue or bypass consent requirements.

## 3. Venues — three recurring tiers

Price per physical location, with **one active booth device included per location on every tier**. A café and a grocery with the same scope pay the same amount; traffic alone is not evidence of value. All tiers include the shared digital booth, branded output, private admin gallery/moderation, and consent-gated contact collection where enabled. No public event wall is included (P2).

| Tier | Exact monthly price | Monthly test range | Annual upfront / monthly equivalent | Proposed differentiation |
|---|---:|---:|---:|---|
| Light | **$99/location** | $79–$119 | **$990/year / $82.50** | One active branded frame; self-managed gallery; setup guide and standard email support. |
| Standard — recommended | **$149/location** | $129–$179 | **$1,490/year / $124.17** | Light + three active frames, reusable seasonal presets, monthly engagement summary, consent-aware contact CSV export. |
| Plus | **$249/location** | $199–$299 | **$2,490/year / $207.50** | Standard + six active frames, one staff-produced creative refresh per quarter (one revision each), quarterly remote performance review, priority support queue. |

The feature allocations above are a proposed entitlement specification, not claims that reporting, scheduling, or plan enforcement already exists. Audit availability before publishing. Priority support means queue priority during business hours, not 24/7 coverage or an uptime SLA. No tier promises additional marketing consent rights.

Annual billing charges ten monthly payments upfront, saving two months (**16.67%**). Monthly subscriptions remain month-to-month; recommend cancellation before renewal to stop future charges, with access through the paid term. Annual renewal and refund terms must be explicit before checkout. Setup and optional hardware are additional, not discounted by annual billing.

**Rationale and disagreements resolved.** Preserve the current $99/$149/$249 amounts (P1) as the least disruptive proposal. $99 and $149 fit the restaurant band and BuzzyBooth's historical $69/$129/$179 benchmarks (R1, R3, R6). $249 is above BuzzyBooth Premium and needs a real service allowance; it is also the historical Simple Booth Select anchor (R6). R5's $99/$199/$399 ladder is a useful test alternative but its decoy-spacing argument does not justify raising the middle tier without value evidence. Plus must be useful to actual buyers, not a fake decoy.

Fold grocery into this ladder rather than carrying forward R3's $399/$699/$1,499 grocery-only tiers. Those relied on assumed foot traffic and non-equivalent chain-wide UGC spend. A single store can start at Standard or Plus; multi-site service is scoped by location and devices. Do not compare all foot traffic to opted-in booth participants or promise incremental sales from photo counts.

**Optional extra device recommendation: +$59/month at the same location**, tested within **$59–$79** (R5). Annual extra-device fee: **$590/year**. Each additional location requires its own subscription and registration; buying a device add-on does not license another store. Quote groups of five or more locations without publishing an unvalidated volume discount. Device enforcement and checkout support are later implementation work.

At Plus, budget at most two service hours per quarter: one hour creative and one hour review/admin. At assumed $40/hour, this averages $26.67/month in service cost; the $100 step above Standard leaves $73.33/month before other incremental costs. Track actual effort and support cost before approving that promise.

## 4. Venue registration/setup — separate one-time fee

Recommend **$199 per new location**, charged with its first subscription invoice for every tier, including BYO-device customers. Test range: **$149–$299**. This is payment for a defined onboarding service, not a hardware purchase, security deposit, or recurring fee.

Includes location/slug registration, configuration of one supplied logo/frame, a 30-minute remote setup and staff orientation, a device/browser readiness check, and one follow-up within the first 14 days. Do not charge registration again for a tier change, same-location device replacement, or renewal. New physical locations incur it separately. No automatic fee waiver or pilot discount is assumed.

**Rationale.** R4 previously recommended free BYO onboarding and $199 local installation; charging $199 for remote setup is a deliberate change, with weaker evidence than the subscription ladder. It funds bounded hands-on work while staying below the historical $351.50 BarSelfie setup, Toast $849, and BentoBox $1,000 anchors (R4, R6). These are different bundles, so they justify a test band rather than proving this fee. If buyers reject it, test $149 against $199 before changing subscription prices. At an assumed two onboarding hours × $40/hour, $199 leaves $119 before other costs.

Keep hardware optional and separately itemized. Proposed **+$499 hardware kit**, range **$449–$599**, covering a compatible refurbished iPad, stand, light, and cables; final SKU, compatibility, shipping, warranty, and returns require supplier validation. R1's historical ~$380 COGS would leave $119 before shipping/returns at $499, so the older $399 kit has too little cushion. Proposed local physical installation **+$199**, range **$199–$299**, only within a confirmed service area. Registration covers remote onboarding; installation covers travel, mounting, and onsite training. Do not bill twice for the same work. No printer, consumables, or free hardware lease is included.

| Example | First invoice | Subsequent monthly invoices | First 12 months total |
|---|---:|---:|---:|
| Light, BYO device, monthly | $199 + $99 = **$298** | **$99** | **$1,387** |
| Standard, BYO device, monthly | $199 + $149 = **$348** | **$149** | **$1,987** |
| Plus, BYO device, monthly | $199 + $249 = **$448** | **$249** | **$3,187** |
| Standard, kit, monthly | $199 + $499 + $149 = **$847** | **$149** | **$2,486** |
| Standard, BYO device, annual | $199 + $1,490 = **$1,689** | No monthly charge | **$1,689** |

Examples exclude tax, shipping, installation, and extra devices. First-year totals include setup once and twelve monthly payments or one annual payment. The current catalog's optional $500/$1,000 kits are not the proposed mandatory $199 registration service (P1); any migration, existing-customer treatment, or replacement of those kits needs separate approval. Recommend grandfathering active paid terms and honoring accepted quotes; apply approved new offers prospectively with clear renewal notice.

## Quick wins — high perceived value for bounded effort

Effort estimates are engineering hypotheses for one developer familiar with the code: small = roughly 0.5–1 day; medium = 2–3 days plus review. Confirm current capabilities first; if a feature already exists, improve its discoverability instead of rebuilding it. None is implemented by this document.

| Priority / idea | Why buyers notice / research trace | Smallest useful scope | Estimated effort / limitation | Package fit / success signal |
|---|---|---|---|---|
| 1. Shareable QR setup card | Makes a web pass feel like a ready event product; reduces BYO friction (R1, R4) | Branded printable card using the existing booth URL, event title, and QR; print-friendly HTML | Small; reuse QR tooling and ensure readable contrast | All tiers; fewer “how do guests join?” support requests |
| 2. Personalized welcome preset | Names, occasion, and date make the booth feel custom without bespoke art (R2, R6) | Safe text fields and a small approved template set; preview before save | Small if config fields exist; avoid arbitrary HTML | Signature+ and corporate; preset adoption and upgrade conversion |
| 3. Curated seasonal frame packs | Korean 4-cut visual quality is the documented wedge (R6) | Three reusable packs assigned through existing frame tooling | Small engineering + separate design time; validate portrait slots and transparency per project rules | Standard+; frame selection and repeat usage |
| 4. Event countdown/download reminder copy | Reduces deadline confusion in time-boxed events (P2) | Show existing expiry time and time zone consistently on host/guest surfaces | Small; use actual purge timing, no new retention promise or outbound messaging | Personal events; fewer expiry-related support requests |
| 5. Post-download social caption | Makes branded sharing easier without a social API integration (R6) | Optional host-supplied handle and copy-caption button after download | Small; no auto-posting or implied sponsorship | Signature+ and venues; copy-button usage, not assumed social reach |
| 6. Monthly engagement summary | Makes recurring value visible to owners (R3, R6) | Admin view of captures and separately counted valid opt-ins from existing data; manual export first | Medium; validate counts and consent semantics; no ROI attribution or automated email dependency | Standard+; owner views and renewal feedback |

Start with QR cards, welcome presets, and curated packs: visible output and setup improvements can raise perceived value without POS integrations. Keep consent controls, accessibility, and moderation available regardless of tier. Defer AI effects, printing logistics, direct POS/CRM integrations, and multi-location dashboards: the research identifies potential value, but they carry greater build, support, or partner dependencies and are not quick wins.

## Approval and validation before implementation

Approve the exact price anchors separately from their test ranges. Ranges are bounds for structured offer tests, not arbitrary sales discretion or permission to change checkout prices.

1. Review sample offers with 5–8 personal hosts, 3–5 corporate planners, and 5–8 venue operators including at least two grocery buyers. Ask what each price must include; record objections and requested service hours. These small samples provide directional evidence, not statistical validation.
2. Test personal $49/$79/$129 against the stated range only if entry conversion or upgrade interest is weak. Track purchase intent, tier choice, and design effort; do not optimize middle-tier share at the expense of total contribution.
3. Scope at least three corporate briefs against $299 and the custom ranges. If the standard package routinely needs more than two labor hours, narrow scope or test $399; do not conceal mandatory fees behind “starting at.”
4. Validate $199 setup acceptance and actual onboarding cost. Compare first-year total, not only monthly price. Track venue usage, support hours, and renewal intent over a 60-day pilot; no assumed grocery traffic-to-revenue conversion.
5. Before any implementation, confirm feature feasibility, design capacity, hardware quotes, retention/download rules, cancellation/refund terms, existing-customer treatment, and how optional devices are enforced. Approve any service commitments explicitly.

Subsequent implementation issues should cover catalog/entitlements and billing, localized marketing figures, corporate quote intake, and any needed checkout purchase-type branching. This spec creates no new tenant type and authorizes no deployment. No research-only change requires a build or production verification; validate document links, arithmetic, and the file diff instead.
