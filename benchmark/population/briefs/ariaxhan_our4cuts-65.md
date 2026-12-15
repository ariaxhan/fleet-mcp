The compose engine always draws a date stamp (top, y=40) and renders guest captions at a fallback zone (y=1628) even when a frame spec defines no captionZone/dateZone. On the PAVA event frames (and any frame whose art carries its own title/date), both overlap the baked-in art.

Fix:
- `frames-v.js`: treat an explicit `"captionZone": null` / `"dateZone": null` in spec_json as disabled; only fall back to the default zones when the key is absent (legacy seeded frames).
- `booth-v.js`: hide the caption input on the edit screen when the selected frame has captions disabled.
- pava specs: null both zones (build-pava.mjs regenerated, D1 re-applied).