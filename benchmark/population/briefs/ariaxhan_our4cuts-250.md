## Symptom

The iPad kiosk shows the "Allow camera & microphone?" prompt repeatedly, not once. Fixed four separate times since 2026-06-05; still regressing in the field.

## Why the previous four fixes did not stop it

All four were correct, and all four are still in the tree:

| # | Date | Fix | Where it lives now |
|---|---|---|---|
| 1 | 2026-06-05 | Stop calling `killStream()` in `resetToLanding()` — keep one stream alive all day | `public/v/assets/booth-v.js:180-202`, `:439-441` |
| 2 | 2026-06-05 | Research spike: 14 iOS failure modes | `_meta/research/ios-camera-permission-kiosk.md` |
| 3 | 2026-06-06 | Force Safari-tab mode (`apple-mobile-web-app-capable: no`, `display: browser`) — standalone PWA never persists the grant (WebKit #215884) | `public/v/_shell.html:11-19`, `public/manifest.json` |
| 4 | 2026-06-17 (#123→#124) | Park `#screen-booth` off-screen instead of `display:none` — the generic `.screen{display:none}` rule ended the track (FM-8) | `public/v/assets/booth-v.css:151-170` |

They all defend the **stream** inside one document. None of them defends the **document**.

## Actual remaining root cause

`resetToLanding()` (`booth-v.js:425`) is a complete in-page reset that deliberately keeps the camera stream alive — but the guest never reaches it. The "make another" button is a plain link:

- `booth-v.js:1034` — `window.__makeAnotherHref__ = location.pathname;`
- `public/assets/result.js:68` — `<a id="link-make-another" href="#">`, href assigned at `:548`
- `public/assets/result.js:528-539` — `guardNav()` only intercepts to flush uploads, then still does `window.location.href = href`

So every guest cycle ends in a **full document reload of the booth**. A fresh document means a fresh `getUserMedia()` call, and iOS Safari's in-session grant does not survive that unless the operator granted persistently in Website Settings. Keeping the `MediaStreamTrack` alive is pointless when the page that owns it is destroyed each cycle.

The idle path (90s walk-away → `resetToLanding()`) does *not* reload, which is why the bug looks intermittent: guests who tap "make another" get prompted, guests who walk away do not.

Secondary document-destroying paths: "See board" (`booth-v.js:1037`) navigates the kiosk off the booth page entirely, and `#retry-btn` (`booth-v.js:1488`) calls `window.location.reload()`.

## Second root cause: the operator runbook prescribes the bug

`_meta/docs/ipad-kiosk-setup.md:9-11` still tells the operator to **Add to Home Screen**, claiming the PWA meta makes it chrome-free. That meta was deliberately set to `no` in fix #3, so the claim is false — and Add-to-Home-Screen is exactly FM-3, which re-prompts on *every cold launch* and cannot be fixed in code. `_meta/plans/IPAD-BOOTH-SETUP-CARD.md:20` says the opposite. Line 57 of the kiosk doc doubles down.

## Third root cause: nothing locks any of it

- `_meta/reference/shipped-hardening-ledger.md` has **zero** camera entries, so the invariants are invisible to the next change.
- `grep -rn "screen-booth" tests/` returns nothing — the 2026-06-17 CSS fix has no regression proof.
- `.claude/CLAUDE.md` has no camera-lifecycle section and there is no pre-commit gate, unlike frames (§1a + `validate-frames.sh`), which stopped regressing once it got both.

## Fix

1. **No document reload in the guest loop.** "Make another" calls `resetToLanding()` in-page; "See board" opens in an in-page overlay; keep href fallbacks for the standalone `/r/<id>` share page where reloads are harmless.
2. **Align the operator docs** on Safari-tab + persistent Website Settings grant; delete the Add-to-Home-Screen instruction.
3. **Lock it:** pre-commit gate for the regression shapes, a Playwright test that asserts `getUserMedia` is called exactly once across two full guest cycles, a ledger entry, and a CLAUDE.md camera-lifecycle section.
