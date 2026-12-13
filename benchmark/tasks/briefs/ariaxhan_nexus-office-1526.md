Owner: Nexus Office chat

## Goal
Make Office news articles last and be searchable: they stay listed, older editions stay reachable, and search finds them.

## Approach
Change the feed retention so articles persist and are searchable: stop the per-slot supersede from hiding older editions (office_feed_news.py retires the previous headlines slot post on each new briefing; office_feed.py filters superseded_by out of every listing), keep every edition listed and pageable, and add the feed posts to the app search (office_search does not cover feed posts). Restore visibility for the already-superseded posts.

## Acceptance
- [ ] News articles no longer disappear from the Office: every published article stays listed and readable, with older editions reachable by scrolling or paging, not hidden by superseding.
- [ ] Superseding is removed or changed so it does not hide articles from the feed; if an edition is replaced, the older edition is still reachable.
- [ ] News articles are searchable in the app: searching for a headline, topic, or phrase from an older article finds it.
- [ ] The 1,162 already-superseded posts are restored to visibility or made searchable, so past articles are not lost.
- [ ] Verified live on the door and the phone: an article from days ago is still listed and findable by search.

<details>
<summary>Original requests and provenance</summary>

Source: Nexus Office side chat user message, 2026-12-07 10:37 PT

> why do the news articles in the office disappear? where do they go? ensure they last. and are searchable.

Text SHA256: `34233dc519d72ea50c50c298225061d261edcde0f30862c472ea234d1b177a2c`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
The articles are not deleted; they are hidden. When a new hourly briefing is published for a slot, the previous headlines post for that slot is marked superseded_by the new briefing id (office_feed_news.py), and every listing query filters out anything with superseded_by set (office_feed.py). 1,162 of 3,029 posts in office-feed.sqlite3 are currently superseded and invisible, including individual stories that were folded into a briefing. The listing also pages at 40 items and curate() keeps only the latest edition of each stream. Search does not cover feed posts at all (office_search.py has no feed/post coverage), so there is no way to find an older article. 'Ensure they last' means the articles stay visible and reachable, not just retained in the database; 'searchable' means the app search finds them.

### Artifacts
- client/office_feed.py
- client/office_feed_news.py
- client/office_news_policy.py
- client/office_search.py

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
      "text": "News articles no longer disappear from the Office: every published article stays listed and readable, with older editions reachable by scrolling or paging, not hidden by superseding."
    },
    {
      "done": false,
      "text": "Superseding is removed or changed so it does not hide articles from the feed; if an edition is replaced, the older edition is still reachable."
    },
    {
      "done": false,
      "text": "News articles are searchable in the app: searching for a headline, topic, or phrase from an older article finds it."
    },
    {
      "done": false,
      "text": "The 1,162 already-superseded posts are restored to visibility or made searchable, so past articles are not lost."
    },
    {
      "done": false,
      "text": "Verified live on the door and the phone: an article from days ago is still listed and findable by search."
    }
  ],
  "approach": "Change the feed retention so articles persist and are searchable: stop the per-slot supersede from hiding older editions (office_feed_news.py retires the previous headlines slot post on each new briefing; office_feed.py filters superseded_by out of every listing), keep every edition listed and pageable, and add the feed posts to the app search (office_search does not cover feed posts). Restore visibility for the already-superseded posts.",
  "artifacts": [
    "client/office_feed.py",
    "client/office_feed_news.py",
    "client/office_news_policy.py",
    "client/office_search.py"
  ],
  "dependencies": [],
  "evidence": [],
  "goal": "Make Office news articles last and be searchable: they stay listed, older editions stay reachable, and search finds them.",
  "interpretation": "The articles are not deleted; they are hidden. When a new hourly briefing is published for a slot, the previous headlines post for that slot is marked superseded_by the new briefing id (office_feed_news.py), and every listing query filters out anything with superseded_by set (office_feed.py). 1,162 of 3,029 posts in office-feed.sqlite3 are currently superseded and invisible, including individual stories that were folded into a briefing. The listing also pages at 40 items and curate() keeps only the latest edition of each stream. Search does not cover feed posts at all (office_search.py has no feed/post coverage), so there is no way to find an older article. 'Ensure they last' means the articles stay visible and reachable, not just retained in the database; 'searchable' means the app search finds them.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Nexus Office side chat user message, 2026-12-07 10:37 PT",
      "text": "why do the news articles in the office disappear? where do they go? ensure they last. and are searchable."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "News articles disappear: superseded posts are hidden and the feed is not searchable"
}
```
<!-- /vaults.issue/v1 -->

</details>

