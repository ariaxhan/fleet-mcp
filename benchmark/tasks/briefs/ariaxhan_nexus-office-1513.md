Owner: Nexus Office chat

## Goal
Redesign the main news page with multiple view options.

## Approach
Redesign the main news page (the feed listing, not the article reader) with multiple view options the reader can switch between, including a list view and an improved card view, with the choice persisting.

## Acceptance
- [ ] The main news page offers multiple view options, including a list view, and the choice persists.
- [ ] The list view shows headline, source, time, and perspective in compact rows that scan quickly.
- [ ] The card view is improved and is not just a vertical stack of blocks.
- [ ] Each story can be understood from the listing without opening it.
- [ ] Verified live on the door and the phone: switching views works, the choice persists, and the page reads cleanly in each view.

<details>
<summary>Original requests and provenance</summary>

Source: Nexus Office side chat, Aria, Dec 6 02:21 PT (layout portion of the message; the model-test portion is separate work)

> but most importantly i wanted the actual main news page to be changed too. the layout. i dont like the vertical scroll cards, i want to have multiple view options like list and stuff

Text SHA256: `80acddf21115210d1bb905576ce28757a43248355928022c995b5a436fa889f0`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
This issue covers the main news page layout only. The model-test portion of the same message (low-quality summaries, test different local models) is separate work; it was run as a model comparison and qwen3.8:27b won. The article reader itself (#1508) already landed and is out of scope.

### Artifacts
- client/phone/office-feed-reader.js
- client/phone/office-feed-reader.css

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
      "text": "The main news page offers multiple view options, including a list view, and the choice persists."
    },
    {
      "done": false,
      "text": "The list view shows headline, source, time, and perspective in compact rows that scan quickly."
    },
    {
      "done": false,
      "text": "The card view is improved and is not just a vertical stack of blocks."
    },
    {
      "done": false,
      "text": "Each story can be understood from the listing without opening it."
    },
    {
      "done": false,
      "text": "Verified live on the door and the phone: switching views works, the choice persists, and the page reads cleanly in each view."
    }
  ],
  "approach": "Redesign the main news page (the feed listing, not the article reader) with multiple view options the reader can switch between, including a list view and an improved card view, with the choice persisting.",
  "artifacts": [
    "client/phone/office-feed-reader.js",
    "client/phone/office-feed-reader.css"
  ],
  "dependencies": [],
  "evidence": [],
  "goal": "Redesign the main news page with multiple view options.",
  "interpretation": "This issue covers the main news page layout only. The model-test portion of the same message (low-quality summaries, test different local models) is separate work; it was run as a model comparison and qwen3.8:27b won. The article reader itself (#1508) already landed and is out of scope.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Nexus Office side chat, Aria, Dec 6 02:21 PT (layout portion of the message; the model-test portion is separate work)",
      "text": "but most importantly i wanted the actual main news page to be changed too. the layout. i dont like the vertical scroll cards, i want to have multiple view options like list and stuff"
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Main news page layout: multiple view options (list, cards, digest)"
}
```
<!-- /vaults.issue/v1 -->

</details>

