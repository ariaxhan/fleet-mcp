Observed 2026-12-10 in a headless Chrome render at 390x2400 of https://office.tail4f309a.ts.net/#feed?category=papers: paper cards, topic chips, filter row and search controls extend past the right edge and are clipped (Studio screenshot /tmp/fix-papers-phone-2612.13448.png). Found while verifying #1672. Acceptance: no horizontal overflow at 375/390 px.

### Do what
Fix the phone feed Papers view so cards, topic chips, filter row and search controls fit within a 390 px viewport.

### Done when
A rendered capture of #feed?category=papers at 390 px shows no horizontal overflow (document scrollWidth equals viewport width).

### Who can do it
lane

### Needs GUI session
yes - the rendered check opens Chrome, which a sandboxed lane cannot launch

### Deadline
2026-12-14T17:00:00-08:00


Owner: Nexus Office chat.

