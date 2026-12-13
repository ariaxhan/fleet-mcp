Owner: Nexus Office chat

## Goal
Per-domain human vs bot vs scanner counts, plus ongoing telemetry on the Office wall.

### Deadline
2026-12-16T12:00:00-08:00

## Acceptance
- [x] Analysis report for 15 domains, Dec 3-9. CHECK: /tmp/cloudflare-real-people-report-2026-12-09.md
- [ ] Telemetry files committed on main. CHECK: git log origin/main -- client/sources/domains.py scripts/domain_telemetry.py tests/test_domains.py
- [ ] Live /api/world has sections.domains with a card. CHECK: curl the door /api/world | jq .sections.domains.card

## Layer 1 - Source record (verbatim)

Source: Aria's exact words: not on file. Lane worked from a coordinator brief (/tmp/cloudflare-real-people-report-2026-12-09.md has no quote).

> not on file

Text SHA256: `3433029090c01dc26f62c46ae299c1a30bc32b254d2748078f1a2fbb6acb95f4`

## Layer 2 - Engineered instruction

### Do what
Classify one week of Cloudflare traffic per domain (done), then land the domain telemetry source, script and tests so the wall shows it continuously.

### Done when
Report exists; client/sources/domains.py, scripts/domain_telemetry.py and tests/test_domains.py are on main and the Domains card is live.

### Non-goals
- Redoing work already landed (see prior_work)

### Key files
- client/sources/domains.py
- scripts/domain_telemetry.py
- tests/test_domains.py

### Constraints
- Verify on the live surface, not a recap

### Prior work

### Route
See artifacts; the lane report holds the exact commands run.

### Simplify
Smallest change that makes Done when hold.

### Concrete example
Report exists; client/sources/domains.py, scripts/domain_telemetry.py and tests/test_domains.py are on main and the Domains card is live.

### Known failure modes
- Lane reports are claims until re-checked live

### Who can do it
lane

### Needs GUI session
yes - Cloudflare token is in login keychain item cloudflare-api-token; headless lanes get rc 36

### Deadline
2026-12-16T12:00:00-08:00

## Interpretation
Left open: telemetry files were untracked in nexus-office at filing (still being built). Free-plan zones expose no bot score or ASN; strict human count is the figure to quote.

### Artifacts
- /tmp/cloudflare-real-people-report-2026-12-09.md
- /tmp/cfh/

### Evidence
- Report: ariaxhan.com 26,068 req, 1,046 strict human
- git status: domains.py, domain_telemetry.py, test_domains.py untracked at filing

### Never contains
- Token or secret values
- Paraphrase presented as Aria's words

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": true,
      "text": "Analysis report for 15 domains, Dec 3-9. CHECK: /tmp/cloudflare-real-people-report-2026-12-09.md"
    },
    {
      "done": false,
      "text": "Telemetry files committed on main. CHECK: git log origin/main -- client/sources/domains.py scripts/domain_telemetry.py tests/test_domains.py"
    },
    {
      "done": false,
      "text": "Live /api/world has sections.domains with a card. CHECK: curl the door /api/world | jq .sections.domains.card"
    }
  ],
  "artifacts": [
    "/tmp/cloudflare-real-people-report-2026-12-09.md",
    "/tmp/cfh/"
  ],
  "deadline": "2026-12-16T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Report: ariaxhan.com 26,068 req, 1,046 strict human",
    "git status: domains.py, domain_telemetry.py, test_domains.py untracked at filing"
  ],
  "goal": "Per-domain human vs bot vs scanner counts, plus ongoing telemetry on the Office wall.",
  "instruction": {
    "constraints": [
      "Verify on the live surface, not a recap"
    ],
    "deadline": "2026-12-16T12:00:00-08:00",
    "do_what": "Classify one week of Cloudflare traffic per domain (done), then land the domain telemetry source, script and tests so the wall shows it continuously.",
    "done_when": "Report exists; client/sources/domains.py, scripts/domain_telemetry.py and tests/test_domains.py are on main and the Domains card is live.",
    "example": "Report exists; client/sources/domains.py, scripts/domain_telemetry.py and tests/test_domains.py are on main and the Domains card is live.",
    "key_files": [
      "client/sources/domains.py",
      "scripts/domain_telemetry.py",
      "tests/test_domains.py"
    ],
    "known_failure_modes": [
      "Lane reports are claims until re-checked live"
    ],
    "layer": 2,
    "needs_gui_session": "yes - Cloudflare token is in login keychain item cloudflare-api-token; headless lanes get rc 36",
    "non_goals": [
      "Redoing work already landed (see prior_work)"
    ],
    "note": "Filed retroactively from the Dec 9, 2026 lane-issue audit (/tmp/lane-issue-audit-report-2026-12-09.md on Studio).",
    "prior_work": [],
    "route": "See artifacts; the lane report holds the exact commands run.",
    "simplify": "Smallest change that makes Done when hold.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Left open: telemetry files were untracked in nexus-office at filing (still being built). Free-plan zones expose no bot score or ASN; strict human count is the figure to quote.",
  "never_contains": [
    "Token or secret values",
    "Paraphrase presented as Aria's words"
  ],
  "owner": "Nexus Office chat",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "source": "Aria's exact words: not on file. Lane worked from a coordinator brief (/tmp/cloudflare-real-people-report-2026-12-09.md has no quote).",
        "text": "not on file"
      }
    ]
  },
  "title": "Know how many real people visit each domain, and keep measuring it"
}
```
<!-- /vaults.issue/v1 -->

</details>

