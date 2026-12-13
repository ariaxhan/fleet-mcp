Owner: Nexus Office chat

## Goal
When a runner task is held/blocked waiting on Aria's input, surface it in Needs You.

## Approach
Surface runner tasks in hold/blocked state whose blocker is Aria's input as Needs You items, with the blocking question and options; tapping opens the issue with the blocking question front and center; the item clears when the blocker is resolved.

## Acceptance
- [ ] A runner task held/blocked on Aria's input appears in Needs You with the blocking question and options.
- [ ] Tapping it opens the issue with the blocking question front and center.
- [ ] The item clears when the blocker is resolved.
- [ ] #1512 (papers folder mapping) appears in Needs You until she answers it.
- [ ] Verified live on the door and the phone: a held-on-Aria task shows in Needs You, and it clears after she answers.

<details>
<summary>Original requests and provenance</summary>

Source: Nexus Office side chat, Aria, Dec 6 02:24 PT, in reply to the explanation that Needs You only shows pr/human-ask/coordinator-question/runner-question and regular issues never appear there

> well the stuff like the paper design you literally need my input

Text SHA256: `3490ee624e4dee54039afd6f4e7abeb2f0bbfa93ae417d43146f9b5cb6c6f744`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
Needs You only shows pr, human-ask, coordinator-question, and runner-question (owner aria) kinds (client/phone/office.js requiresYou). A regular GitHub issue parked in hold/blocked because it waits on Aria's decision never surfaces there, so the work stalls silently. #1512 is the live example: the runner held it waiting on her folder mapping decision. Note: the folder mapping was decided Dec 6 02:25 PT (Noted collection in the app, papers tab), so #1512 itself is now unblocked; the general mechanism is still needed.

### Artifacts
- client/phone/office.js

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
      "text": "A runner task held/blocked on Aria's input appears in Needs You with the blocking question and options."
    },
    {
      "done": false,
      "text": "Tapping it opens the issue with the blocking question front and center."
    },
    {
      "done": false,
      "text": "The item clears when the blocker is resolved."
    },
    {
      "done": false,
      "text": "#1512 (papers folder mapping) appears in Needs You until she answers it."
    },
    {
      "done": false,
      "text": "Verified live on the door and the phone: a held-on-Aria task shows in Needs You, and it clears after she answers."
    }
  ],
  "approach": "Surface runner tasks in hold/blocked state whose blocker is Aria's input as Needs You items, with the blocking question and options; tapping opens the issue with the blocking question front and center; the item clears when the blocker is resolved.",
  "artifacts": [
    "client/phone/office.js"
  ],
  "dependencies": [],
  "evidence": [],
  "goal": "When a runner task is held/blocked waiting on Aria's input, surface it in Needs You.",
  "interpretation": "Needs You only shows pr, human-ask, coordinator-question, and runner-question (owner aria) kinds (client/phone/office.js requiresYou). A regular GitHub issue parked in hold/blocked because it waits on Aria's decision never surfaces there, so the work stalls silently. #1512 is the live example: the runner held it waiting on her folder mapping decision. Note: the folder mapping was decided Dec 6 02:25 PT (Noted collection in the app, papers tab), so #1512 itself is now unblocked; the general mechanism is still needed.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Nexus Office side chat, Aria, Dec 6 02:24 PT, in reply to the explanation that Needs You only shows pr/human-ask/coordinator-question/runner-question and regular issues never appear there",
      "text": "well the stuff like the paper design you literally need my input"
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Issues blocked on Aria input should appear in Needs You"
}
```
<!-- /vaults.issue/v1 -->

</details>

