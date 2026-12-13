Owner: Nexus Office chat

## Goal
Give weather its own simple dedicated view, separate from news.

## Approach
Give weather its own simple, dedicated spot separate from the news feed: weather is not first in the news and is not mixed into the news list as a story; the view shows current conditions and a short forecast per city, readable at a glance, with active alerts shown plainly only when there is something to warn about.

## Acceptance
- [ ] Weather no longer appears first in the news tab and is not mixed into the news list as a story.
- [ ] Weather has its own dedicated simple view: current conditions and a short forecast per city, readable at a glance.
- [ ] Active alerts are shown plainly (what, where, until when) only when there is something to warn about.
- [ ] No WMO codes, no raw alert dumps, no news-story formatting for weather.
- [ ] Verified live on the door and the phone: the news tab reads as news, and the weather spot shows simple current conditions.

<details>
<summary>Original requests and provenance</summary>

Source: Nexus Office side chat, Aria, Dec 6 02:44 PT

> also the weather functionality looks broken. in the office news tab. weather doesnt have to be the first one always i dont know why it is. and when i open the actual entry its just a super long jumbled mess that makes zero sense. weather should be super simple and honestly have its own custom ui/viewer/spot not just be thrown in with the news.

Text SHA256: `ed591a2fcf8f047ebb6e273be5ecc79c542b92e236a98e5c67a5139af241d41a`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
Weather is first by design: client/office_feed.py:393 sorts the feed leads with weather first. The entry is a jumble because weather_rows() crams NWS alerts for CA and NY plus current weather and three-day forecasts for Los Angeles, San Francisco, and NYC into one news story via the local model (weather-format). The live entry reads as a wall of advisory text, timestamps, and affected areas.

### Artifacts
- client/office_feed_news.py
- client/office_feed.py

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
      "text": "Weather no longer appears first in the news tab and is not mixed into the news list as a story."
    },
    {
      "done": false,
      "text": "Weather has its own dedicated simple view: current conditions and a short forecast per city, readable at a glance."
    },
    {
      "done": false,
      "text": "Active alerts are shown plainly (what, where, until when) only when there is something to warn about."
    },
    {
      "done": false,
      "text": "No WMO codes, no raw alert dumps, no news-story formatting for weather."
    },
    {
      "done": false,
      "text": "Verified live on the door and the phone: the news tab reads as news, and the weather spot shows simple current conditions."
    }
  ],
  "approach": "Give weather its own simple, dedicated spot separate from the news feed: weather is not first in the news and is not mixed into the news list as a story; the view shows current conditions and a short forecast per city, readable at a glance, with active alerts shown plainly only when there is something to warn about.",
  "artifacts": [
    "client/office_feed_news.py",
    "client/office_feed.py"
  ],
  "dependencies": [],
  "evidence": [],
  "goal": "Give weather its own simple dedicated view, separate from news.",
  "interpretation": "Weather is first by design: client/office_feed.py:393 sorts the feed leads with weather first. The entry is a jumble because weather_rows() crams NWS alerts for CA and NY plus current weather and three-day forecasts for Los Angeles, San Francisco, and NYC into one news story via the local model (weather-format). The live entry reads as a wall of advisory text, timestamps, and affected areas.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Nexus Office side chat, Aria, Dec 6 02:44 PT",
      "text": "also the weather functionality looks broken. in the office news tab. weather doesnt have to be the first one always i dont know why it is. and when i open the actual entry its just a super long jumbled mess that makes zero sense. weather should be super simple and honestly have its own custom ui/viewer/spot not just be thrown in with the news."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Weather: own simple dedicated view, not first in news and not a jumbled story"
}
```
<!-- /vaults.issue/v1 -->

</details>

