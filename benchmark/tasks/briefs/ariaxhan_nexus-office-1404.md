Owner: Nexus Office chat.

In one line: Restyle the Office paper reader to use the Office theme (system font, Office Palette) instead of the Paper Rooms look (warm paper, serif, green accent).

Goal: The paper reader looks like it belongs in the Office app. Same content, same structure, same behavior (text-size control, outline, original link, Ask an agent) — only the styling changes to match the rest of the app.

Why: Aria, Dec 2 23:12 PT, main chat: "the paper reader in the office. its the same one as paper rooms. its nice but can u change the styling so it matches the rest of the app?" The reader works well, but it reads as a different app pasted in: warm paper background, serif body type, and a green accent that exists nowhere else in the Office.

Origin: Aria, Dec 2 23:12 PT, main chat. Filed for the runner to build.

What to change (file app/Shared/PaperReader.swift, 216 lines):
- The private `RoomInk` struct (lines 31-51) is Paper Rooms' palette from paper-rooms src/styles/tokens.css: warm paper bg (#fafaf7 light / #181815 dark), near-black ink, secondary grey, hairline, one green (#1e5c40 / #7fbf9e). Remove it and use the Office `Theme` colors from app/Office/Views/Theme.swift and app/Office/Model/Palette.swift instead: `Theme.text` for body ink, `Theme.dim` / `Theme.faint` for secondary text, `Theme.hairline` for rules, `Theme.green` only where the Office itself uses green as an accent, and the Office background (no warm-paper `ink.bg` on the scroll view or the navigation bar).
- Serif type becomes the Office system font. The Office rule (Theme.swift) is "System font throughout." Replace `design: .serif` with the Office font path (the `.officeFont` modifier / system design) on: the title (25pt semibold), the abstract (16pt italic), the section paragraphs (16pt), the section-directory headings (14pt), the failure text (15pt), and level-2 section headings. The abstract keeps its italic; only the typeface changes.
- The green accent becomes the Office accent. The plate ref label, the level-1 section headings, and the Done button currently tint `ink.green` (Paper Rooms green). Use the Office accent the way the rest of the app does (Theme.green / the app's standard accent), not the Paper Rooms green.
- Keep the monospace labels (plate ref, paper id, venue, section labels, VIEW ORIGINAL / PDF) — they are labels, not the Paper Rooms look, and the Office uses monospace for labels elsewhere. Keep the tracking and sizes.
- Keep the behavior exactly: the text-size menu (Larger / Smaller / Reset, AppStorage office.reader.scale), the section outline with scroll-to, text selection in paragraphs, the original/PDF links, the copy-ID / share / Ask an agent menu, and the Done button.

## Acceptance
- [ ] `RoomInk` is gone from PaperReader.swift; no Paper Rooms hex value (#fafaf7, #181815, #1a1a17, #eceae2, #1e5c40, #7fbf9e) remains in the file.
- [ ] Every color in the reader comes from the Office `Theme` / `Palette` (text, dim, faint, hairline, accent), resolved per color scheme, so Light and Dark follow the machine like the rest of the app.
- [ ] No serif design remains in the reader; body, title, abstract, and section text use the Office system font path. The abstract stays italic.
- [ ] The reader background is the Office background, not warm paper, in both Light and Dark.
- [ ] Behavior is unchanged: text-size menu works, outline scrolls to sections, paragraphs are selectable, original/PDF links work, copy-ID / share / Ask an agent work, Done dismisses.
- [ ] Verified on the app in both Light and Dark: the reader reads as part of the Office, next to a Summary or Needs You page, with no warm-paper or serif remnant.

