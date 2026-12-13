## What
Aria said Dec 5 20:22 PT: "the news tab is confusing. the text is too blocky, the content is super hard to read because its just blocks of text, and the sources aren't accessible (should be able to open the full original article in the app). i also don't like the design, it makes it hard to see everything and the scroll layout just isn't doing it."

## Scope
Redesign the news/briefing reader for readability (client/phone/office-feed-reader.js, office.js). What Aria asked for:

- Real typographic hierarchy and spacing instead of blocky paragraphs. The reader currently renders blocks as plain paragraphs and headings in a reading-column dialog.
- Sources visible and tappable inline, not buried. Sources already exist: a collapsed "Sources and provenance" section at the bottom of the article, with a per-source "Read {title}" button that opens the publisher article in-app via /api/feed/source, plus an "Open original publisher page" fallback. The problem is discoverability: the sources sit in a collapsed section at the bottom. Move them inline, next to the claims they support, so each source is visible and tappable where it is read.
- Layout and scroll redesign so everything is easy to see. The current scroll layout is not doing it: the briefing cards, the perspective cards (Left / Center / Right), and the article body should read as one clean, scannable page.

## Acceptance
- [ ] The briefing article uses real typographic hierarchy and spacing (headings, paragraphs, and quotes are visually distinct and easy to scan), not blocky plain paragraphs.
- [ ] Every source is visible and tappable inline next to the claim it supports, and tapping it opens the full original publisher article in the app.
- [ ] The layout and scroll make the whole briefing easy to see: coverage line, perspective cards, and article body read as one clean page.
- [ ] Verified live on the door and the phone: a briefing renders with the new hierarchy, sources are tappable inline, and the original article opens in-app.

