## Symptom
`tests/marketing.spec.js:13` ('home (English) renders at root with lang=en') FAILS on the `ipad-webkit` project — `await expect(page.locator('nav').first()).toBeVisible()` times out. Pre-existing (fails on clean `main`); landed with the nav refactor (784652d / marketing-architecture PR), NOT the consent/audio work.

## Root cause
`src/components/Nav.astro`:
- L49 desktop nav: `<nav class="hidden lg:flex …">` — visible only ≥ `lg` (1024px).
- L86–87 mobile nav: `<nav>` inside `#mobile-menu` which is `hidden` until the hamburger toggles it.
- iPad Pro 11 portrait viewport = **834px** (< 1024). So both `<nav>` elements are hidden; only the `lg:hidden` hamburger (L79) is visible. `nav.first()` resolves to the hidden desktop nav → assertion fails.

Navigation is still *reachable* (hamburger works), so this is two things:
1. **A real responsive decision:** should iPad portrait (768–1023px) get the full nav, or is the hamburger correct there? If full nav is wanted, the breakpoint likely should be `md:flex` (768px) not `lg:flex`. Decide with Aria.
2. **A weak e2e assertion:** `nav.first()` is brittle — it should assert the *appropriate* nav per viewport (hamburger visible + reachable on small; desktop nav on large), not 'first nav visible'.

## Scope — also SWEEP for more (don't stop at this one)
- Other elements hidden at a breakpoint with **no visible fallback** in the 768–1023px band (grep `hidden`/`lg:`/`md:`/`sm:` across `src/components`, `src/page-sections`, `src/pages`).
- Render every marketing page at **375 / 768 / 834 / 1440**, check: no element clipped/invisible that should show, zero console errors, hamburger reachable, focus rings, tap targets (W7.6).
- Audit `tests/marketing.spec.js` (+ other specs) for other over-strict / wrong-viewport assertions.
- Confirm KO (`/ko/`) and ES (`/es/`) routes have the same nav behavior.

## Done =
- The failing test passes on BOTH `chromium` and `ipad-webkit` (fixed correctly — not by deleting the assertion).
- Sweep findings either fixed in the same PR or filed as follow-up issues.
- `npm test` green; `npm run build` clean; verify-deploy after merge.
- PR `Closes` this issue.