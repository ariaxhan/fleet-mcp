---
topic: pricing v3 — four commercial buckets
date: 2026-12-15
status: recommendation-only
scope: personal events, corporate events, venue setup, venue subscriptions
---

# Pricing v3 — four buckets for approval

Recommend **personal events at $49 / $79 / $119**, **corporate events starting at $399 with a quote**, **venue registration/setup at $199 per location**, and **venue subscriptions at $99 / $149 / $249 per location per month**. All figures are USD, before applicable tax. These are proposed prices, not approved or deployed prices.

The brief names three audiences but asks for four buckets. This spec counts venue setup and recurring service separately: (1) personal events, (2) corporate events, (3) venue registration/setup, (4) venue subscriptions. Restaurants, cafés, and grocery stores share the venue ladder; store category alone does not determine price.

This document changes no checkout amounts, marketing figures, billing behavior, or tenant types. Implementation follows approval in separate issues. Source material is the pinned local research; competitor figures below are historical observations from May 2026, not newly verified market prices. Test ranges are alternative prices to validate, not customer-facing ranges or permission for discretionary discounts.

## Evidence and reconciliation

| Source | Useful evidence | How v3 uses it |
|---|---|---|
| [pricing.md §1–4, §6](pricing.md) | Restaurant marketing sweet spot $79–$129/mo; roughly $150 ceiling for a single discretionary tool; BYO vs hardware distinction; $380 estimated kit COGS | Keep entry at $99; require concrete service value above $149; separate equipment costs from software and setup |
| [pricing-v2.md, Line 1](pricing-v2.md#line-1--per-event-rental) | Attended rentals roughly $475–$619 for 3 hours; proposed self-service rental $399 / $749 / $1,299 | Useful corporate service anchor, but equipment/printing rental bundles are not equivalent to a BYO-device web pass |
| [pricing-v2.md, Lines 2–4](pricing-v2.md) | Restaurant $99 / $149 / $199; grocery $399 / $699 / $1,499 with weak direct comps; BYO onboarding $0, kit $399, install $199 | Retain restaurant-led entry/middle; unify grocery rather than infer willingness to pay from foot traffic; make paid onboarding scope explicit |
| [pricing-tier-psychology.md, Parts 1–2 and validation](pricing-tier-psychology.md) | $99 / $199 / $399 proposal; two months free annually; extra-device band $59–$79/mo | Use three distinct options, annual price at 10× monthly, optional extra device at $69/mo; do not copy the higher ladder without evidence |
| [competitors.md, competitor profiles and implications](competitors.md) | Snappic $29/event or $79/event Business; LumaBooth $18–$20/mo; BuzzyBooth $69 / $129 / $179 / $500; Simple Booth $49–$249/mo; BarSelfie $351.50 setup + $31.50/mo; corporate vendors use quotes | Anchor personal software to software comps, venue pricing to venue-native competitors, corporate to scoped work |

The research disagrees: v1 recommends one tier, v2 separate restaurant/grocery ladders, psychology recommends $99/$199/$399, and competitors recommends $79/$129/$199. V3 favors a simple shared venue ladder close to current catalog prices, with three tiers as requested. The $249 upper tier needs service differentiation and validation; it is not proven by a $399 psychology anchor. Choice-effect percentages and claims about middle-tier conversion are hypotheses, not forecasts for our buyers. Use “Recommended” rather than an unsubstantiated “Most Popular” badge.

For baseline only, [the current catalog](../../functions/lib/pricing.js) has a $49 event pass, $15 cover-file / $50 cover-design / $20 extra-week add-ons, $99/$149/$249 monthly venue plans, annual prices at 10× monthly, and $500/$1,000 setup kits. The recommendation below deliberately distinguishes covers from capture frames and registration from hardware; these are not equivalent catalog renames.

## 1. Personal events — three self-serve tiers

Birthdays, showers, weddings, reunions, and similar private celebrations use the same ladder. A wedding label does not trigger a surcharge. All tiers are software-only, BYO compatible device, one event URL and one capture station, digital capture/download, QR sharing, standard frame library, and an event public photo wall with moderation. No mandatory guest contact gate, hardware, prints, delivery, attendant, or bespoke frame artwork is included.

| Tier | Exact one-time price | Test band | Capture window | Differentiation |
|---|---:|---:|---|---|
| Party | $49 | $39–$59 | 72 hours | Template cover with editable name/date; standard capture frames |
| Celebration — recommended | $79 | $69–$89 | 72 hours | Party + customer-uploaded cover + coordinated cover/frame preset picker; self-serve preview |
| Keepsake | $119 | $99–$129 | 7 days | Celebration + organizer bulk digital download and ready-to-share thank-you graphic |

All windows start at the host's scheduled start time, shown with timezone before purchase. Recommend download access for 30 days after capture ends, then deletion; this is a proposed retention change requiring separate implementation, privacy-copy review, and storage costing. Current event expiry/purge must not be described as already supporting it. Do not advertise unlimited retained storage. No per-photo bill or automatic paid overage; acceptable-use limits must be disclosed before launch if needed.

**Rationale:** $49 preserves the current software entry and sits between historical Snappic $29 and $79 event licenses [competitors.md]. $79 pays for a coordinated self-serve presentation rather than labor; $119 adds convenience and a longer window without implying a staffed rental. Their $30 then $40 gaps offer understandable upgrades; the exact prices are product judgments, not competitor-proven willingness to pay. The current $49+$15 upload totals $64 and $49+$20 extension totals $69, so bundles must demonstrate added value rather than merely relabel existing add-ons. Keep bespoke design out of self-serve tiers to avoid support-heavy weddings at software margins.

Proposed extension: **+$20 for seven additional capture days**, test $15–$30, one extension per personal booking; no bespoke cover service in self-serve checkout. Retention follows the extended end date. Reconcile extension economics and existing purchases before implementation. Existing bookings retain their purchased entitlements.

## 2. Corporate events — starting at $399, request a quote

Recommended display: **“Corporate events starting at $399. Request a quote.”** Corporate parties and brand activations take this path when they need business branding approval, procurement, coordinated delivery, multiple stations, or reporting. A personal host requesting custom managed work also needs a quote; do not charge solely by email domain.

The $399 minimum covers one event, one location, one capture station, up to 72 hours, BYO device, one template-based branded cover and capture frame, one revision round, a 30-minute remote setup call, and a post-event aggregate session-count summary. Guest digital sharing is included. Standard business-hours support only; no event-day response SLA. No hardware, printing, travel, attendant, CRM integration, lead capture, or custom domain is bundled.

| Scope | Planning range per event | Quoting rule |
|---|---:|---|
| One-station company party, template branding | $399–$799 | $399 is genuinely purchasable for the minimum scope above |
| Activation with multiple stations, more creative, or scheduled live remote support | $800–$2,500 | Quote station count, creative rounds, hours, and support coverage separately |
| Multi-location, multi-day, staffed, or integration-heavy engagement | $2,500–$5,000+ | Discovery and costed statement of work; no implied ceiling |

These are proposed budgeting bands, not observed corporate transaction data. V2's $399 self-service rental and $475–$619 attended floor explain the anchor, while [competitors.md's Snapbar and Movebooth profiles](competitors.md) support a quote-led sales motion. Because our base excludes equipment, the $350 premium over a $49 personal pass must pay for defined creative/setup/reporting work; a bare branded web link does not justify it. Pilot the anchor within **$299–$499** before committing broadly.

A future quote request should collect date/timezone, capture duration, location count, simultaneous stations, expected attendance, device ownership, creative needs, support hours, budget, and any printing or data needs. Proposed commercial terms: written scope, 50% deposit and balance seven days before start; bookings inside seven days paid in full. Cancellation/rescheduling terms require explicit agreement before accepting payment. None of this flow is built by this document.

Corporate is a commercial segment, not a third database tenant type. [Venue vs Event](../reference/venue-vs-event.md) says event guests have no contact capture. Corporate lead generation would require separately designed consent/data handling; do not enable venue gates or promise marketing lists for corporate events as part of pricing approval.

## 3. Venues — one-time registration/setup

Recommend **$199 per new location**, test **$99–$299**, required with any monthly tier. This buys tenant/branding configuration, one template-based branded frame, a device/network readiness check, one remote staff training session up to 45 minutes, and a launch checklist. Standard plan configuration is included; additional creative work is quoted. Charge setup once on the first invoice; no repeat fee on renewal or plan upgrade. Each additional location has its own setup charge. A new station at an existing location does not incur full registration again unless separately scoped installation is needed.

This is a change from v2's free BYO onboarding. The rationale is real onboarding labor, supported by v2's $199 install benchmark and historical BarSelfie's $351.50 setup [competitors.md], rather than an unexplained registration toll. $199 is below the research's $849 Toast / $1,000 BentoBox onboarding comparisons, but those broader products are not direct equivalents. If buyers need no assistance, test a clearly disclosed setup waiver with annual prepay; do not make an opaque recurring discount permanent.

Hardware is **additional and optional**. Default to BYO compatible device. Use **$499 per starter kit** as a planning target, test **$399–$599**, subject to a fresh bill of materials before offering it. V1's $380 COGS would leave $119 before fulfillment/warranty at $499, versus just $19 at $399. Equipment must specify tablet model, stand, light, cables, ownership, shipping, and warranty; no promise that historical hardware estimates remain procurable. Local installation target **+$199**, test $149–$299, limited to a quoted service area with travel separately itemized. Neither equipment nor installation replaces the $199 onboarding scope; explain each line to avoid double-charging for the same work. Do not launch a premium kit price without a defined bill of materials.

## 4. Venues — three recurring subscription tiers

Applies equally to restaurants, cafés, grocery stores, and other ongoing installations. Prices are **per location**, include **one simultaneous capture station**, and exclude setup/equipment. Frames count active venue-specific frames; the standard global library remains available on every tier.

| Tier | Monthly | Test band / month | Annual prepaid total | Effective monthly | Proposed entitlement difference |
|---|---:|---:|---:|---:|---|
| Light | $99 | $79–$109 | $990 | $82.50 | One branded frame, guest digital sharing, private admin moderation, consent controls |
| Standard — recommended | $149 | $129–$179 | $1,490 | $124.17 | Light + three active branded frames, self-serve seasonal preset swaps, monthly aggregate engagement summary |
| Plus | $249 | $199–$299 | $2,490 | $207.50 | Standard + six active branded frames, one template-based creative refresh per quarter, priority business-hours support |

Annual is **10 months paid for 12 months of service**: 16.67% below monthly billing, prepaid, not a monthly charge. No annual discount on registration or hardware by default. Monthly service renews monthly; cancellation prevents the next renewal. Annual cancellation prevents renewal at term end; refund policy must be settled before launch. Never imply a recurring venue's photos auto-expire like event photos: current architecture has no automatic venue photo expiry.

**Rationale:** $99/$149 sits near the research's $79–$129 sweet spot and BuzzyBooth $129/$179 anchors. $249 matches historical Simple Booth's top public tier and preserves current catalog continuity, but is expensive for a single independent café. The creative service and support scope must earn that premium. Do not advertise it as guaranteed revenue growth. The psychology doc's $399 flagship would require much stronger operational value than this package.

Grocery buyers choose by the same scope, not assumed visitor counts. V2's $399–$1,499 grocery ladder relied on uncertain engagement assumptions and chain-level UGC comparisons; foot traffic is not measured booth reach or incremental sales. More demanding chains can request scoped services beyond this ladder, without publishing a fourth monthly tier.

Optional extra station: **$69/mo at the same location**, test **$59–$79**, or **$690/year** with annual billing. This follows the psychology doc's recommended band and remains below historical Simple Booth add-on pricing. A second location buys its own plan and setup; the extra-station fee must not become a location discount. Multi-location discounts remain quoted, with no automatic percentage promised.

First-invoice examples with BYO hardware: Light monthly **$298** ($199 + $99); Standard monthly **$348**; Plus monthly **$448**. Standard annual **$1,689** ($199 + $1,490). Standard monthly with the proposed $499 kit **$847**, excluding shipping/tax. Annual equivalent figures must never replace the actual upfront total in checkout disclosures.

## Quick wins — high perceived value for bounded build cost

Estimates are directional engineering effort, not commitments; each needs design, QA, and entitlement review. Existing surfaces are starting points, not proof that the proposed feature ships today. Prioritize reusable output/presentation features over integrations.

| Priority / idea | Customer value and proposed packaging | Existing basis / research rationale | Estimated effort and boundary |
|---|---|---|---|
| 1. Coordinated occasion presets with name/date preview | Makes a $79 personal upgrade tangible; Standard gets seasonal venue presets | Frame assignments in `functions/api/admin/venue-frames.js`; aesthetic gap in competitors.md | 1–3 days plus design; reuse portrait frame specs and 1080×1920 transparent art, no freeform editor |
| 2. Downloadable QR welcome sign | Host prints a polished sign; include in every personal tier and venue setup | Shared `/v/<slug>/` URL and QR delivery model; v2 self-setup guide | 0.5–1.5 days; browser-print layout, no print fulfillment |
| 3. Pre-event readiness checklist and test capture | Reduces day-of failures and makes onboarding concrete; all tiers | V2 onboarding friction; shared capture engine | 1–2 days; check permissions/network and guide a test, no unsupported device guarantee |
| 4. Thank-you graphic using existing cover art | Useful post-party keepsake; $119 personal differentiation | Existing cover asset concept; competitor emphasis on branded output | 1–2 days; one downloadable graphic, no guest email campaign or address collection |
| 5. Aggregate monthly summary | Venue can see use without an analytics project; Standard+ | `sessions` completion data; competitors.md analytics gap | 2–4 days for a minimal admin summary; count completed sessions, no unique-person, attribution, or ROI claims; email automation later |
| 6. Organizer bulk download | Removes repetitive saves; proposed Keepsake value | Existing media/session ownership and admin moderation surfaces | 2–4 days, conditional on a spike; enforce organizer access, exclude hidden/deleted assets, bound archive size and expiry; defer if large-file delivery is costly |

Ship presets, QR signs, and readiness guidance first. Bulk export and summary delivery are the next bets after checking data access and retention behavior. Do not make unbuilt entitlements purchasable. POS/CRM integrations, SMS campaigns, AI retouching, hardware printing, custom domains, and a chain dashboard are larger workstreams, not cheap tier-fillers.

## Economics, validation, and approval boundaries

These are price recommendations rather than a margin forecast: processing, storage/download traffic, onboarding time, creative labor, and support costs have not been measured for these bundles. At $199 setup, a provisional 1.5-hour labor budget at $50/hour leaves $124 before payment fees and overhead. A $399 corporate minimum with three labor hours at $50/hour leaves $249 before infrastructure, processing, and overhead. Plus's $100/month premium over Standard must cover quarterly creative work and incremental support; track actual time before promising response guarantees. These labor rates/budgets are explicit planning assumptions, not findings from the cited research.

Validate with concept cards and structured buyer interviews before any live price experiment: five personal hosts, three corporate organizers, and five venue operators including one grocery. Record selected tier, rejected price, expected inclusions, and willingness to pay setup separately. Small samples provide directional evidence only. For early approved pilots, measure checkout completion, support minutes per booking, onboarding hours, plan mix, monthly retention, and reasons for lost sales. Do not interpret research's suggested middle-tier share as an automatic success target.

Approve or revise separately: personal prices/windows and retention; corporate minimum/scope and quote terms; mandatory venue setup and hardware separation; monthly/annual ladder and station unit; and which proposed features will exist before sale. Keep current purchases on their agreed terms; migration and grandfathering need an explicit implementation decision.

After numerical sign-off, separate implementation issues should cover catalog/checkout and any new commercial branching, corporate quote intake, entitlements/retention, setup-vs-hardware line items, and localized marketing with actual invoice totals. This research issue performs none of those changes and does not authorize deployment.
