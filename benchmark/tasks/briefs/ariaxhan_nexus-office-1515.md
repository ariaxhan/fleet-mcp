Owner: Nexus Office chat

## Goal
Migrate the PR/issue detail views to the current v2 styling.

## Approach
Migrate the detail readers (PR detail and issue detail, rendered in the detail dialog) to the current v2 styling so they match the Watch / Feed / Ask / Find shell; typography, spacing, buttons, and theme match v2; do not change functionality.

## Acceptance
- [ ] The PR detail view uses the current (v2) styling, matching the Watch / Feed / Ask / Find shell — same typography, spacing, buttons, and theme.
- [ ] The issue detail view matches as well.
- [ ] Merge, Review, discussion, diff, timeline, labels, and Reply all still work.
- [ ] Verified live on the door and the phone: opening PR #1411 shows the current styling, not the classic one.

<details>
<summary>Original requests and provenance</summary>

Source: Nexus Office side chat, Aria, Dec 6 02:29 PT, with a screenshot of PR #1411 (ariaxhan/nexus-office, 'Checks and review')

> wtf why is this using classic office styling instead of the current one.

Text SHA256: `bc30165f9ad493c341861b071a7d382b7a1c87c2e34b0fad8c284a034fad2993`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
office-v2.css says 'The accepted Watch / Feed / Ask / Find shell. Existing detail readers remain.' The PR/issue detail (githubDetail in client/phone/office.js) renders into a detail dialog (sheet() in client/phone/office-ui.js, a &lt;dialog id="detail"&gt; with #detail-body), and that dialog still uses the classic office.css styling (Georgia serif, old theme). So the PR detail looks like the old Office while the rest of the app uses the current shell.

### Artifacts
- client/phone/office.js
- client/phone/office-ui.js
- client/phone/office-v2.css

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
      "text": "The PR detail view uses the current (v2) styling, matching the Watch / Feed / Ask / Find shell — same typography, spacing, buttons, and theme."
    },
    {
      "done": false,
      "text": "The issue detail view matches as well."
    },
    {
      "done": false,
      "text": "Merge, Review, discussion, diff, timeline, labels, and Reply all still work."
    },
    {
      "done": false,
      "text": "Verified live on the door and the phone: opening PR #1411 shows the current styling, not the classic one."
    }
  ],
  "approach": "Migrate the detail readers (PR detail and issue detail, rendered in the detail dialog) to the current v2 styling so they match the Watch / Feed / Ask / Find shell; typography, spacing, buttons, and theme match v2; do not change functionality.",
  "artifacts": [
    "client/phone/office.js",
    "client/phone/office-ui.js",
    "client/phone/office-v2.css"
  ],
  "dependencies": [],
  "evidence": [],
  "goal": "Migrate the PR/issue detail views to the current v2 styling.",
  "interpretation": "office-v2.css says 'The accepted Watch / Feed / Ask / Find shell. Existing detail readers remain.' The PR/issue detail (githubDetail in client/phone/office.js) renders into a detail dialog (sheet() in client/phone/office-ui.js, a <dialog id=\"detail\"> with #detail-body), and that dialog still uses the classic office.css styling (Georgia serif, old theme). So the PR detail looks like the old Office while the rest of the app uses the current shell.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Nexus Office side chat, Aria, Dec 6 02:29 PT, with a screenshot of PR #1411 (ariaxhan/nexus-office, 'Checks and review')",
      "text": "wtf why is this using classic office styling instead of the current one."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Detail views (PR/issue) still use classic styling, not the current v2 shell"
}
```
<!-- /vaults.issue/v1 -->

</details>

