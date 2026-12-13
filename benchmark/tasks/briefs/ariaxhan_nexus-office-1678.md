Owner: Nexus Office chat

## Goal
Lock the Feed card format for Build 60: synthesis restored, Key Points, three extras (Try it, Who's talking, If you liked this), structured article formatting, and categories; the preview stays as is.

### Deadline
2026-12-10T12:00:00-08:00

## Acceptance
- [ ] Expanded view order: image, category, headline, source+time, what happened, try it (only real actions), key points (3), full story, how it applies to our work, who's talking, if you liked this, sources as links; CHECK: simulator FeedExpandedTests on a live long read
- [ ] Article prose is structured (paragraphs, headings, lists, quotes, tappable inline links, images in flow), no raw HTML/markdown; CHECK: simulator screenshot of a long read
- [ ] Six categories (AI, Startups, Hackathons, Pop Culture, Long Reads, Earthquakes near me) as chips and as the tag on every card; preview otherwise unchanged; CHECK: simulator screenshot
- [ ] Build 60 installed on the iPhone; CHECK: devicectl lists app.nexusoffice.Mobile 60

## Layer 1 - Source record (verbatim)

Source: Relayed by the coordinator in the Claude lane dispatch prompt to Studio lane 'vulu', 2026-12-10; original Aria message locator not supplied (relay, not first-party).

> Lock the Feed card format with the synthesis restored, a Key Points section, three creative extras, and a formatting fix in the expanded view, plus categories. Verify on the simulator against the live server and ship it in the next build.
> LOCKED FORMAT (Aria, Dec 10, 2026, updated with synthesis, Key Points, three extras, and the formatting fix):
> - Preview (collapsed card, UNCHANGED): image at top where available, category tag, headline, source + time, short one-to-two-line summary of what happened. No full article text in the preview card.
> - Expanded view (tap to open), top to bottom:
>   1. Image where available
>   2. Category
>   3. Headline
>   4. Source + time
>   5. What happened, the short summary
>   6. Try it, near the top where it is useful: a one-tap action that fits the item. For a model release, a button that opens the model or tool. For a hackathon, a countdown plus add to calendar. Only show it where a real action exists.
>   7. Key points: three short bullet points summarizing the key points
>   8. The detail, the full story with key points and why it matters
>   9. How it applies to our work, the synthesis: what it means for Aria's work and what we could do with it
>   10. Who's talking: a short section showing what people are saying about the story, notable reactions and the social pulse around it, with sources
>   11. If you liked this: a related stories section, showing related items across categories, tappable to open them
>   12. Sources at the bottom, as links
> - The expanded view carries the full detail, including the synthesis, Key Points, and the three extras. The preview never does.
> FORMATTING FIX (Aria's words, Dec 10, 2026): "the article is pulled raw and becomes a big blob of text." Fix the expanded view formatting: parse article content into real structure, paragraphs with spacing, headings, lists where the article has them, quotes, inline links as tappable words, images in flow. No raw HTML or markdown showing, no wall of unbroken text. Apply to the full story detail and the synthesis.
> CATEGORIES: add categories to the Feed, so cards are grouped or filterable by category. Use these: AI (engineering, frontier model releases, agent systems), Startups (founder news), Hackathons, Pop Culture, Long Reads (Substack and Medium), Earthquakes near me. Every card tagged to its category, with the category visible on the card.
> Do NOT change the card preview. Do NOT change the briefing content itself, only how the feed is displayed.

Text SHA256: `ba941d8c33589a8077bcb562320984bf5bf025d17f74ed1fca432a3912979610`

## Layer 2 - Engineered instruction

### Do what
Ours: GET /api/feed/extras (client/office_feed_extras.py) generates key points, synthesis and attributed reactions once per post on first open and caches them; try it and related are read from the feed. Publisher HTML keeps lists and quotes (office_feed_article.py); Google News links resolve to the publisher. Native: FeedExpanded.swift sections + FeedProse formatter in Feed.swift's ArticleScreen; six topic chips.

### Done when
Build 60 on the iPhone opens a Feed card into the locked expanded order with formatted full story and synthesis, and cards carry one of six categories.

### Non-goals
- Changing the card preview
- Changing briefing content

### Key files
- client/office_feed_extras.py
- client/office_feed_article.py
- client/office_feed_source.py
- client/office_api.py
- app/Shared/Feed.swift
- app/Shared/FeedExpanded.swift
- ios/project.yml

### Constraints
- Preview card unchanged
- Briefing content unchanged; display only
- No token values printed

### Prior work
- cf47090 Build 58 teaser cards (#1675)
- ca9afe9 Build 59 images/interests (#1676)

### Route
clean copy of main, xcodegen, archive+export in a one-shot gui/501 job (team 8TBWTVY269), devicectl install from the MacBook to 2FFCB8B8-9724-5951-A4C9-FDA25A58AD28

### Simplify
Extras are a separate cached table; the post record is never edited by the extras.

### Concrete example
LONG READS · Every Developer Wants a Jarvis. So I Built One · Try it: View Kepler on GitHub · Key points · full story · How it applies to our work

### Known failure modes
- SSH codesign errSecInternalComponent: sign in GUI session
- devicectl needs the full device UUID
- locked phone blocks install

### Who can do it
lane

### Needs GUI session
yes - building, signing, and installing the app on the iPhone needs a logged-in GUI session on the MacBook, same way Build 59 was installed

### Deadline
2026-12-10T12:00:00-08:00

## Interpretation
Deadline Dec 10, 2026, 12:00 PT. Who: lane. Needs GUI session: yes. Assumptions: synthesis comes from the post's own relevance field when present, else is generated (Claude Haiku) from the article text; Who's talking shows only voices verifiable in the article text or the Hacker News thread for the exact URL; items outside the six categories are tagged News; Try it is omitted when no real action exists.

### Artifacts
- /tmp/feed-format-final-report-2026-12-10.md (Studio)

### Evidence

### Never contains
- token values
- full article text on preview cards

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "Expanded view order: image, category, headline, source+time, what happened, try it (only real actions), key points (3), full story, how it applies to our work, who's talking, if you liked this, sources as links; CHECK: simulator FeedExpandedTests on a live long read"
    },
    {
      "done": false,
      "text": "Article prose is structured (paragraphs, headings, lists, quotes, tappable inline links, images in flow), no raw HTML/markdown; CHECK: simulator screenshot of a long read"
    },
    {
      "done": false,
      "text": "Six categories (AI, Startups, Hackathons, Pop Culture, Long Reads, Earthquakes near me) as chips and as the tag on every card; preview otherwise unchanged; CHECK: simulator screenshot"
    },
    {
      "done": false,
      "text": "Build 60 installed on the iPhone; CHECK: devicectl lists app.nexusoffice.Mobile 60"
    }
  ],
  "artifacts": [
    "/tmp/feed-format-final-report-2026-12-10.md (Studio)"
  ],
  "deadline": "2026-12-10T12:00:00-08:00",
  "dependencies": [],
  "evidence": [],
  "goal": "Lock the Feed card format for Build 60: synthesis restored, Key Points, three extras (Try it, Who's talking, If you liked this), structured article formatting, and categories; the preview stays as is.",
  "instruction": {
    "constraints": [
      "Preview card unchanged",
      "Briefing content unchanged; display only",
      "No token values printed"
    ],
    "deadline": "2026-12-10T12:00:00-08:00",
    "do_what": "Ours: GET /api/feed/extras (client/office_feed_extras.py) generates key points, synthesis and attributed reactions once per post on first open and caches them; try it and related are read from the feed. Publisher HTML keeps lists and quotes (office_feed_article.py); Google News links resolve to the publisher. Native: FeedExpanded.swift sections + FeedProse formatter in Feed.swift's ArticleScreen; six topic chips.",
    "done_when": "Build 60 on the iPhone opens a Feed card into the locked expanded order with formatted full story and synthesis, and cards carry one of six categories.",
    "example": "LONG READS · Every Developer Wants a Jarvis. So I Built One · Try it: View Kepler on GitHub · Key points · full story · How it applies to our work",
    "key_files": [
      "client/office_feed_extras.py",
      "client/office_feed_article.py",
      "client/office_feed_source.py",
      "client/office_api.py",
      "app/Shared/Feed.swift",
      "app/Shared/FeedExpanded.swift",
      "ios/project.yml"
    ],
    "known_failure_modes": [
      "SSH codesign errSecInternalComponent: sign in GUI session",
      "devicectl needs the full device UUID",
      "locked phone blocks install"
    ],
    "layer": 2,
    "needs_gui_session": "yes - building, signing, and installing the app on the iPhone needs a logged-in GUI session on the MacBook, same way Build 59 was installed",
    "non_goals": [
      "Changing the card preview",
      "Changing briefing content"
    ],
    "note": "Request relayed by coordinator; original locator not supplied.",
    "prior_work": [
      "cf47090 Build 58 teaser cards (#1675)",
      "ca9afe9 Build 59 images/interests (#1676)"
    ],
    "route": "clean copy of main, xcodegen, archive+export in a one-shot gui/501 job (team 8TBWTVY269), devicectl install from the MacBook to 2FFCB8B8-9724-5951-A4C9-FDA25A58AD28",
    "simplify": "Extras are a separate cached table; the post record is never edited by the extras.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Deadline Dec 10, 2026, 12:00 PT. Who: lane. Needs GUI session: yes. Assumptions: synthesis comes from the post's own relevance field when present, else is generated (Claude Haiku) from the article text; Who's talking shows only voices verifiable in the article text or the Hacker News thread for the exact URL; items outside the six categories are tagged News; Try it is omitted when no real action exists.",
  "never_contains": [
    "token values",
    "full article text on preview cards"
  ],
  "owner": "Nexus Office chat",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "source": "Relayed by the coordinator in the Claude lane dispatch prompt to Studio lane 'vulu', 2026-12-10; original Aria message locator not supplied (relay, not first-party).",
        "text": "Lock the Feed card format with the synthesis restored, a Key Points section, three creative extras, and a formatting fix in the expanded view, plus categories. Verify on the simulator against the live server and ship it in the next build.\nLOCKED FORMAT (Aria, Dec 10, 2026, updated with synthesis, Key Points, three extras, and the formatting fix):\n- Preview (collapsed card, UNCHANGED): image at top where available, category tag, headline, source + time, short one-to-two-line summary of what happened. No full article text in the preview card.\n- Expanded view (tap to open), top to bottom:\n  1. Image where available\n  2. Category\n  3. Headline\n  4. Source + time\n  5. What happened, the short summary\n  6. Try it, near the top where it is useful: a one-tap action that fits the item. For a model release, a button that opens the model or tool. For a hackathon, a countdown plus add to calendar. Only show it where a real action exists.\n  7. Key points: three short bullet points summarizing the key points\n  8. The detail, the full story with key points and why it matters\n  9. How it applies to our work, the synthesis: what it means for Aria's work and what we could do with it\n  10. Who's talking: a short section showing what people are saying about the story, notable reactions and the social pulse around it, with sources\n  11. If you liked this: a related stories section, showing related items across categories, tappable to open them\n  12. Sources at the bottom, as links\n- The expanded view carries the full detail, including the synthesis, Key Points, and the three extras. The preview never does.\nFORMATTING FIX (Aria's words, Dec 10, 2026): \"the article is pulled raw and becomes a big blob of text.\" Fix the expanded view formatting: parse article content into real structure, paragraphs with spacing, headings, lists where the article has them, quotes, inline links as tappable words, images in flow. No raw HTML or markdown showing, no wall of unbroken text. Apply to the full story detail and the synthesis.\nCATEGORIES: add categories to the Feed, so cards are grouped or filterable by category. Use these: AI (engineering, frontier model releases, agent systems), Startups (founder news), Hackathons, Pop Culture, Long Reads (Substack and Medium), Earthquakes near me. Every card tagged to its category, with the category visible on the card.\nDo NOT change the card preview. Do NOT change the briefing content itself, only how the feed is displayed."
      }
    ]
  },
  "title": "Phone Feed Build 60: locked expanded view (synthesis, Key Points, Try it, Who's talking, If you liked this), structured article formatting, six categories"
}
```
<!-- /vaults.issue/v1 -->

</details>

