Rebuild the **entire public marketing surface** to match the finished design-tool export at \`~/Downloads/our4cuts/\`, pixel-for-pixel, inside the existing Astro component + typed-content architecture (NOT raw HTML — project CLAUDE.md §2).

## Scope
- New brand: coral \`#e07a5f\` / cream \`#f2f0eb\` / slate \`#3f415c\` (real palette lives in each export page's inline \`<style>\`; the shipped \`colors_and_type.css\` is STALE green catering tokens — ignore it).
- New IA (adopt wholesale, ×3 locales en//ko//es): home, /events, /events/order, /restaurants, /restaurants/order, /clubs, /pricing, /about, /contact + split legal (/privacy /terms /refund /shipping /qa restyled).
- Retire b/ business tree + /events/purchase with redirects.
- Locales: EN + ES authored carefully; KO via codex CLI.

## Non-negotiable boundaries
- **Do NOT touch booth/camera:** public/v, public/church, functions/v, functions/api, functions/r, functions/media, mobile.
- **Do NOT ship the dead order mockups** — the new order pages have no checkout wiring. Graft the new look onto the live \`/api/order/upload\` → \`/api/stripe/checkout\` + \`/api/inquiry\` + \`/api/contact\` backend.
- Keep legal routes split (legally load-bearing, linked from booth consent).
- Full a11y + mobile preserved (keyboard, focus rings, drawer/cookie/a11y widget, 375/768/1440, zero console errors).

## Verification
Build + local wrangler serve + per-route screenshot diff vs source @ 3 widths + exercised checkout/inquiry/contact + 3-locale resolution + green pre-commit hooks + adversary pass.

Commission: \`_meta/commissions/active/2026-06-17-our4cuts-landing-rebuild.md\`