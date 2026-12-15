Add 4 branded booth frames for the Holdaak Fried Chicken venue, modeled on the Don Melt frames (brand logo top, our4cuts footer, colored portrait hole borders, 1080x1920 with 4 transparent portrait windows).

- `scripts/gen-holdaak-frames.mjs` — generator (single source of truth for holes + art)
- `_meta/frames/holdaak/01-04.png` — 4 variants (red borders / blush / staggered+sprinkles / cream+brown)
- `_meta/frames/holdaak.sql` — idempotent venue + frame upserts

Provisioned live via `scripts/provision-booth.mjs --update`; frames renamed in admin to Holdaak1-4. Live: https://our4cuts.com/v/holdaak/
