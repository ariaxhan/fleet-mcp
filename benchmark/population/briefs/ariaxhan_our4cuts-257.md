## Symptom

`tests/layout.spec.js` "booth screen centering" fails at 375 / 768 / 1440 on `main`. All three failures are `toHaveScreenshot` mismatches on `screen-landing`; the centering assertions themselves pass.

## Cause

The helper is stale, the booth is fine.

`forceScreen()` was written to mirror `booth-v.js` `show()`, but `show()` gained a second responsibility with ambient standby (#211/#212):

```js
document.body.classList.toggle('ambient-active', name === 'ambient');
```

`body.ambient-active` hides `.vchrome`, the cookie banner, and the a11y controls for full-bleed attract mode. A booth that boots into ambient leaves the class set, and `forceScreen()` only moved `.active` — so every screenshot after that was captured with the chrome missing. The diff reads like a layout shift; it is actually the header and cookie banner being absent.

## Fix

Teach the helper the rest of `show()`'s contract. The snapshots then match their ORIGINAL baselines, which is the useful part: it proves the booth layout never regressed, so no re-baselining was warranted.

## Verification

`npx playwright test tests/layout.spec.js` → 6 passed (chromium + ipad-webkit), against the unmodified baseline PNGs.

## Worth noting

This is the second time a test helper duplicating app behavior has drifted from the app. The helper exists to avoid touching app code; the cost is that it silently rots whenever `show()` grows. Worth considering whether it should call the real `show()` through a test hook instead.