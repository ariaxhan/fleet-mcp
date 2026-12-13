Owner: Nexus Office chat

## Goal
Redesign the news tab header.

## Approach
Redesign the news tab header (the top space of the Feed/news view): change the 'Top Stories' color to the app's own accent/ink instead of Apple styling, move the date to the top right, and carry the simple weather in the same top space.

## Dependencies
ariaxhan/nexus-office#1517 (weather simple view shown in this header)
ariaxhan/nexus-office#1513 (news page layout; the header sits above whichever view is chosen)

## Acceptance
- [ ] "Top Stories" no longer reads as Apple styling; it uses the app's own color.
- [ ] The date sits at the top right of the news header.
- [ ] The same top space carries the simple weather (current conditions), not a weather story in the list.
- [ ] Verified live on the door and the phone: the news header shows the new color, the date top right, and the weather in the top space.

<details>
<summary>Original requests and provenance</summary>

Source: Nexus Office side chat, Aria, Dec 6 02:45 PT

> yeah and change the color of "top stories" it just looks too apple. move the date to the top right and basically use that top space for the weather as well

Text SHA256: `abcb346912e80d5cae3604f4fead79ef218309d1662f400fe581a53642574b30`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
The weather shown in this header is the simple view from #1517, not a weather story in the list. The header sits above whichever news page view is chosen (#1513).

### Artifacts
- client/phone/office-feed-reader.css
- client/phone/office.css

### Evidence

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "\"Top Stories\" no longer reads as Apple styling; it uses the app's own color."
    },
    {
      "done": false,
      "text": "The date sits at the top right of the news header."
    },
    {
      "done": false,
      "text": "The same top space carries the simple weather (current conditions), not a weather story in the list."
    },
    {
      "done": false,
      "text": "Verified live on the door and the phone: the news header shows the new color, the date top right, and the weather in the top space."
    }
  ],
  "approach": "Redesign the news tab header (the top space of the Feed/news view): change the 'Top Stories' color to the app's own accent/ink instead of Apple styling, move the date to the top right, and carry the simple weather in the same top space.",
  "artifacts": [
    "client/phone/office-feed-reader.css",
    "client/phone/office.css"
  ],
  "dependencies": [
    "ariaxhan/nexus-office#1517 (weather simple view shown in this header)",
    "ariaxhan/nexus-office#1513 (news page layout; the header sits above whichever view is chosen)"
  ],
  "evidence": [],
  "goal": "Redesign the news tab header.",
  "interpretation": "The weather shown in this header is the simple view from #1517, not a weather story in the list. The header sits above whichever news page view is chosen (#1513).",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Nexus Office side chat, Aria, Dec 6 02:45 PT",
      "text": "yeah and change the color of \"top stories\" it just looks too apple. move the date to the top right and basically use that top space for the weather as well"
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "News tab header: Top Stories color, date top right, weather in the top space"
}
```
<!-- /vaults.issue/v1 -->

</details>

