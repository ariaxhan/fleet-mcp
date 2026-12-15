## Want
The booth currently uses a single 5s countdown for all 4 shots (`CONFIG.countdownSeconds`). Give the guest a longer lead on the first photo to settle into pose 1, then run the remaining three shots faster.

## Behavior
- Shot 1: 5 second countdown
- Shots 2–4: 3 second countdown each

## Files
- `public/v/assets/booth-v.js` — add `shotCountdowns` array; capture loop reads per-shot value (falls back to `countdownSeconds`).