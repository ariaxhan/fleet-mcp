Landing-page frame audit + refresh (paired with the unified content-pipeline frame generation, agent: live).

## Problems
- **Frames cropped** in every display box except the hero strips (`object-fit: cover` in landscape/square boxes). Worst: Events "Perfect for" grid jammed portrait 2:3 frames into a 170px landscape sliver. A cropped 4-cut loses cuts + the baked caption.
- **Caption↔visual mismatches:** beach "Believe" couple labeled "Wedding", beach friends labeled "Graduation".
- **Duplicate:** `branded-hero.jpg` (BOBA HAVEN) used for BOTH "Pop-ups" and "Exhibitions" in the same grid.
- **Baked-in text bugs:** "7st" birthday typo, "LOREM IPSUM" artifacts on the boba frame.
- **Invisible button:** final-CTA `.btn-inv` was coral-text-on-white (~3:1) → washed out to blank on the navy band.

## Fixes
- Every frame box: `object-fit: cover` → `contain` (never crops); showcase tiles get portrait `2/3` aspect to fill edge-to-edge.
- `.final .btn-inv` → coral fill + white text (high contrast on slate; global `.btn-inv` untouched for pricing cards).
- Removed the "Party" sample tile (all 3 locales) per request.
- Wired 7 new per-occasion themed frames (from the shared generation pipeline) into home hero/samples, Events hero + occasion grid, About hero, Restaurants hero + success stories. Each frame matches its caption; themes deliberately varied (wedding ivory/gold, kids bright teal/pink, grad navy/gold, popup coral, exhibition gallery-white, boba taro/caramel, MINA cream/navy).

Verified live via browser screenshots across home/events/restaurants/about: full frames, no crop, no dupes, captions match.