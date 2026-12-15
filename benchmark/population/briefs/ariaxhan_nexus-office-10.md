🔧 ready to build

Two counts that should be objects.

## The in-tray

Open issues are a number in a panel. They should be a stack of paper visible from across the room, so a drowning desk looks different from a clear one before you read anything.

Data is already in the snapshot: `station.issues[]`, each with `number`, `title`, `labels`, `bot_last`, `updatedAt`.

- [ ] A tray on each desk, one sheet per open issue
- [ ] Stack height scales with count and caps gracefully. A desk with 27 issues should look worse than one with 4 without becoming a skyscraper
- [ ] Sheets needing a human (`bot_last`) tint differently and sit on top
- [ ] Click the tray to open that desk's issue list
- [ ] Merge into the static geometry; rebuild only when counts change. `Office.update()` already has the signature-compare hook for this

## The mailroom

Intake is the one part of the pipeline with **no representation in the room at all**, and it is exactly where things go missing: captured, cached, and never filed.

The intake summary already carries what is needed:

| field | means |
| --- | --- |
| `cached` | seen and stored, not yet filed |
| `filed` | became an issue |
| `would_file` | a dry run says these are next |
| `excluded` | deliberately skipped |
| `stale`, `stale_reason` | **the snapshot itself is not current** |
| `sources`, `on_disk` | which feeds ran, and how much each holds |

- [ ] A mailroom near the door: pigeonholes per source (granola, mobile capture, email), stacked by what is waiting
- [ ] **`stale: true` must dominate the display.** A mailroom that renders a stale count as a current one is the exact false-green this whole project exists to kill; the room should show the staleness reason where the count would go
- [ ] Click a pigeonhole for what is in it and why it has not been filed
- [ ] `excluded` is visible, not hidden. Deliberately skipped and accidentally dropped must never look the same
