## What

A standalone, reusable engine ("Pagewright") that turns a business *brief* (scraped from Google/Yelp, or supplied directly) into a published one-page website. our4cuts is its first consumer (custom venue/event homepages by tier; auto-generated "claim it" preview sites for venues with no website).

## Key decisions (this issue locks them)

- **Standalone repo, not in our4cuts.** Built and tested in isolation; our4cuts imports it as a dependency. Dependency points one way — the engine never imports anything about venues/frames/our4cuts.
- **Stateless + runtime-agnostic core.** `Brief → SiteSpec → HTML`. No database in the engine; state (leads, sites, billing) lives in consumers. Cloudflare/R2 are a consumer deployment choice, injected via providers.
- **LLM fills validated slots; never authors markup.** Facts come from data, not the model. This is the anti-slop guarantee.
- **Engine = generation only.** Discovery-state, outreach (Resend), payments (Stripe), hosting, auth all stay in the consumer (our4cuts).

## Handoff

Full self-contained build handoff for the new repo: `_meta/handoffs/pagewright-handoff.md` (contract, repo layout, provider/pack interfaces, anti-slop guardrails, M0–M6 milestones, standalone definition-of-done).

## Scope of THIS issue

- [x] Architecture decision + handoff doc (in our4cuts)
- [ ] New `pagewright` repo built standalone through M5 (tracked in that repo)
- [ ] our4cuts integration (M6): add dependency, author our4cuts pack, render route, discovery cron, Resend outreach, Stripe claim

## Context

Brainstorm thread: two modes (inbound venue signup with direct input; outbound auto-discover + auto-generate + claim-to-pay). Reuses our4cuts D1/R2/Resend/Stripe at integration time. Note: this is a **new product line** that intentionally departs from VISION.md's "no customer-facing AI / no self-serve" pilot-1 anti-requirements — kept as a separate surface to avoid drift.