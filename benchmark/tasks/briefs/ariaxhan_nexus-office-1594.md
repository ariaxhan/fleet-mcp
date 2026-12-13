Owner: Nexus Office chat

## Goal
Know what Google has indexed for ariaxhan.com and which URLs the Dec 9 'Page with redirect' alert names.

### Deadline
2026-12-11T12:00:00-08:00

## Dependencies
ariaxhan/nexus-office#1591

## Acceptance
- [ ] The URLs behind the Dec 9 'Page with redirect' alert are listed from Search Console.
- [ ] https://ariaxhan.com/sitemap.xml (34 URLs incl. /resume/) is submitted and its read status recorded.
- [ ] Indexed vs not-indexed counts per Search Console Pages report are recorded on this issue.

## Layer 1 - Source record (verbatim)

Source: Main chat (c9a881cd-2504-4f11-8d8a-6d475535e358), Aria to Muse, Dec 9, 2026, 20:18 PT

> do check the indexing on my site + all seo aeo stuff. file that as a good runner test

Text SHA256: `2e4c4616fea334d4676efc5058d811e69e18a3e9251b9d663774d7d8ed64c680`

Source: Main chat (c9a881cd-2504-4f11-8d8a-6d475535e358), Aria to Muse, Dec 9, 2026, 20:18 PT

> ensure its in the right format and everything and follow it till its done

Text SHA256: `84b239b922305a22c576ddf41f41f4f9de435603534d011047a9a9c4a28bc1d5`

## Layer 2 - Engineered instruction

### Do what
Using the cloud browser's existing Google session for Aria's account, open Search Console for ariaxhan.com: Pages report -&gt; 'Page with redirect' URL list; Sitemaps -&gt; submit sitemap.xml; record counts.

### Done when
All three acceptance conditions hold with Search Console values recorded on this issue.

### Non-goals
- Redesigning the site or changing its content.
- Paying for any SEO tool or service.
- Any change to the live site that is not a safe, reversible fix.

### Key files
- https://ariaxhan.com
- https://ariaxhan.com/sitemap.xml
- https://ariaxhan.com/robots.txt
- https://github.com/ariaxhan/personalsite

### Constraints
- Never ask Aria to sign in or paste anything.
- No spending.

### Prior work
- Parent audit: ariaxhan/nexus-office#1591 (Dec 9, 2026).

### Route
ariaxhan/nexus-office

### Simplify
One dashboard setting or record; verify with curl.

### Concrete example
curl -s https://ariaxhan.com/sitemap.xml returns valid XML listing the site pages; the report lists each check as pass, fail, or blocked.

### Known failure modes
- If the cloud browser Google session is gone, record blocked; do not guess.

### Who can do it
lane-with-google-session

### Needs GUI session
no - Live-site reads and Search Console checks need no keychain or screen; a headless lane can do the work. Search Console access needs her Google sign-in, which is a separate blocked step, not a GUI session.

### Deadline
2026-12-11T12:00:00-08:00

## Interpretation
Blocked only on Google access. 'Page with redirect' is usually benign (Google reports the redirecting URL and indexes the target); this confirms which.

### Artifacts
- https://ariaxhan.com
- /tmp/seo-aeo-audit-report-2026-12-09.md

### Evidence
- www.ariaxhan.com is NXDOMAIN at the authoritative NS (Dec 10), so the alert cannot be about www. Live redirects that exist: http://ariaxhan.com -&gt; 301 https; no-trailing-slash paths (e.g. /resume, /work) -&gt; 308 to the slash form. Old URLs from the prior Next.js site are other candidates. Which one Google flagged is unknowable without Search Console.
- Eight key pages already blocked since Nov 24 on updating Aria's saved Google password (existing re-index queue).
- The audit lane had no Google session; nothing here was guessed.

### Never contains
- Guesses about Search Console data without access.
- Requests for Aria to sign in or paste anything.
- Paid tools or services.

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "The URLs behind the Dec 9 'Page with redirect' alert are listed from Search Console."
    },
    {
      "done": false,
      "text": "https://ariaxhan.com/sitemap.xml (34 URLs incl. /resume/) is submitted and its read status recorded."
    },
    {
      "done": false,
      "text": "Indexed vs not-indexed counts per Search Console Pages report are recorded on this issue."
    }
  ],
  "artifacts": [
    "https://ariaxhan.com",
    "/tmp/seo-aeo-audit-report-2026-12-09.md"
  ],
  "deadline": "2026-12-11T12:00:00-08:00",
  "dependencies": [
    "ariaxhan/nexus-office#1591"
  ],
  "evidence": [
    "www.ariaxhan.com is NXDOMAIN at the authoritative NS (Dec 10), so the alert cannot be about www. Live redirects that exist: http://ariaxhan.com -> 301 https; no-trailing-slash paths (e.g. /resume, /work) -> 308 to the slash form. Old URLs from the prior Next.js site are other candidates. Which one Google flagged is unknowable without Search Console.",
    "Eight key pages already blocked since Nov 24 on updating Aria's saved Google password (existing re-index queue).",
    "The audit lane had no Google session; nothing here was guessed."
  ],
  "goal": "Know what Google has indexed for ariaxhan.com and which URLs the Dec 9 'Page with redirect' alert names.",
  "instruction": {
    "constraints": [
      "Never ask Aria to sign in or paste anything.",
      "No spending."
    ],
    "deadline": "2026-12-11T12:00:00-08:00",
    "do_what": "Using the cloud browser's existing Google session for Aria's account, open Search Console for ariaxhan.com: Pages report -> 'Page with redirect' URL list; Sitemaps -> submit sitemap.xml; record counts.",
    "done_when": "All three acceptance conditions hold with Search Console values recorded on this issue.",
    "example": "curl -s https://ariaxhan.com/sitemap.xml returns valid XML listing the site pages; the report lists each check as pass, fail, or blocked.",
    "key_files": [
      "https://ariaxhan.com",
      "https://ariaxhan.com/sitemap.xml",
      "https://ariaxhan.com/robots.txt",
      "https://github.com/ariaxhan/personalsite"
    ],
    "known_failure_modes": [
      "If the cloud browser Google session is gone, record blocked; do not guess."
    ],
    "layer": 2,
    "needs_gui_session": "no - Live-site reads and Search Console checks need no keychain or screen; a headless lane can do the work. Search Console access needs her Google sign-in, which is a separate blocked step, not a GUI session.",
    "non_goals": [
      "Redesigning the site or changing its content.",
      "Paying for any SEO tool or service.",
      "Any change to the live site that is not a safe, reversible fix."
    ],
    "note": "Follow-up filed by the #1591 audit lane; parent issue holds the full report.",
    "prior_work": [
      "Parent audit: ariaxhan/nexus-office#1591 (Dec 9, 2026)."
    ],
    "route": "ariaxhan/nexus-office",
    "simplify": "One dashboard setting or record; verify with curl.",
    "who_can_do_it": "lane-with-google-session"
  },
  "interpretation": "Blocked only on Google access. 'Page with redirect' is usually benign (Google reports the redirecting URL and indexes the target); this confirms which.",
  "never_contains": [
    "Guesses about Search Console data without access.",
    "Requests for Aria to sign in or paste anything.",
    "Paid tools or services."
  ],
  "owner": "Nexus Office chat",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "source": "Main chat (c9a881cd-2504-4f11-8d8a-6d475535e358), Aria to Muse, Dec 9, 2026, 20:18 PT",
        "text": "do check the indexing on my site + all seo aeo stuff. file that as a good runner test"
      },
      {
        "source": "Main chat (c9a881cd-2504-4f11-8d8a-6d475535e358), Aria to Muse, Dec 9, 2026, 20:18 PT",
        "text": "ensure its in the right format and everything and follow it till its done"
      }
    ]
  },
  "title": "Search Console for ariaxhan.com: identify 'Page with redirect' URLs, submit sitemap, confirm coverage (blocked on Google access)"
}
```
<!-- /vaults.issue/v1 -->

</details>

