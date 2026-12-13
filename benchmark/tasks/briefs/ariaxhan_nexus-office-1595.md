Owner: aria

## Goal
Prove end to end that a runner lane flagged as needing a GUI session runs as a direct child of the gui/501 daemon and reads the login keychain, closing the last open verification item of the SSH-to-GUI fix (commit 8ddb688).

### Deadline
2026-12-09T22:30:00-08:00

## Acceptance
- [ ] The lane reports exit code 0 reading TBS_ELEVENLABS_API_KEY and a 51-character value length, without printing or recording the value itself.
- [ ] The attempt's boundary.json records session: gui.

## Layer 1 - Source record (verbatim)

Source: SSH-to-GUI fix agent brief, Dec 9, 2026 (coordinator task from the Dec 9 voice-call order)

> Verify live: run a real lane that needs the keychain (e.g. read the ElevenLabs key) through the fixed path and show it succeeds; show a lane that does not need it still runs.

Text SHA256: `18b0a52719ed4154b720b39f001b8dc000c43b8d1cc5aaf9fe2e95426ffbaa44`

## Layer 2 - Engineered instruction

### Do what
In the lane, run `security find-generic-password -s TBS_ELEVENLABS_API_KEY -w`, capture the exit code and the value's character length only, and report both. Never print, record, or transmit the value itself.

### Done when
The lane reports exit code 0 and a 51-character value length, and the attempt's boundary.json records session: gui.

### Non-goals
- Reading any other keychain item
- Changing the fix or the runner code
- Publishing or messaging anything

### Key files
- runner/lane_boundary.py (the fix, already landed as 8ddb688; do not modify)

### Constraints
- Never print or record the key value itself; report only the exit code and the character length.
- Do not message Aria directly.

### Prior work
- Commit 8ddb688 routes GUI-flagged lanes outside Seatbelt as children of the gui/501 daemon.
- A one-shot GUI process read the key with exit code 0 (51 characters); the same command from a non-GUI SSH session returns code 36.
- Recent headless lanes record session: headless in boundary.json.

### Route
lane

### Simplify
This is a minimal proof run: one shell command, report two numbers (exit code, length).

### Concrete example
Expected result: exit code 0, value length 51, boundary.json session gui.

### Known failure modes
- A headless lane would return exit code 36 from the security command; that would mean the GUI routing did not apply.
- Printing the key value would be a secret leak; the lane must report length only.

### Who can do it
lane

### Needs GUI session
yes - the lane must read the login keychain (TBS_ELEVENLABS_API_KEY); a headless SSH lane gets macOS code 36.

### Deadline
2026-12-09T22:30:00-08:00

## Interpretation
The fix (8ddb688) routes GUI-flagged lanes outside Seatbelt as children of the gui/501 daemon. The mechanism is proven by a one-shot GUI process and by headless lanes recording session: headless. What is still unproven is a real runner lane with Needs GUI session = yes reading the key. This issue is that proof run: a minimal lane that reads the key and reports only the exit code and value length.

### Artifacts
- Fix commit 8ddb688 on nexus-office main
- Report /tmp/ssh-gui-fix-report-2026-12-09.md on the Studio

### Evidence
- Fix commit 8ddb688 on nexus-office main: GUI-flagged lanes launch as direct children of the gui/501 daemon.
- Verified live Dec 9, 2026: a gui-run process read TBS_ELEVENLABS_API_KEY with exit code 0 (51-character value, never printed); the same command from a non-GUI SSH session returns code 36.
- Recent headless lanes record session: headless in boundary.json.

### Never contains
- the ElevenLabs key value itself
- any keychain secret value

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "The lane reports exit code 0 reading TBS_ELEVENLABS_API_KEY and a 51-character value length, without printing or recording the value itself."
    },
    {
      "done": false,
      "text": "The attempt's boundary.json records session: gui."
    }
  ],
  "artifacts": [
    "Fix commit 8ddb688 on nexus-office main",
    "Report /tmp/ssh-gui-fix-report-2026-12-09.md on the Studio"
  ],
  "deadline": "2026-12-09T22:30:00-08:00",
  "dependencies": [],
  "evidence": [
    "Fix commit 8ddb688 on nexus-office main: GUI-flagged lanes launch as direct children of the gui/501 daemon.",
    "Verified live Dec 9, 2026: a gui-run process read TBS_ELEVENLABS_API_KEY with exit code 0 (51-character value, never printed); the same command from a non-GUI SSH session returns code 36.",
    "Recent headless lanes record session: headless in boundary.json."
  ],
  "goal": "Prove end to end that a runner lane flagged as needing a GUI session runs as a direct child of the gui/501 daemon and reads the login keychain, closing the last open verification item of the SSH-to-GUI fix (commit 8ddb688).",
  "instruction": {
    "constraints": [
      "Never print or record the key value itself; report only the exit code and the character length.",
      "Do not message Aria directly."
    ],
    "deadline": "2026-12-09T22:30:00-08:00",
    "do_what": "In the lane, run `security find-generic-password -s TBS_ELEVENLABS_API_KEY -w`, capture the exit code and the value's character length only, and report both. Never print, record, or transmit the value itself.",
    "done_when": "The lane reports exit code 0 and a 51-character value length, and the attempt's boundary.json records session: gui.",
    "example": "Expected result: exit code 0, value length 51, boundary.json session gui.",
    "key_files": [
      "runner/lane_boundary.py (the fix, already landed as 8ddb688; do not modify)"
    ],
    "known_failure_modes": [
      "A headless lane would return exit code 36 from the security command; that would mean the GUI routing did not apply.",
      "Printing the key value would be a secret leak; the lane must report length only."
    ],
    "layer": 2,
    "needs_gui_session": "yes - the lane must read the login keychain (TBS_ELEVENLABS_API_KEY); a headless SSH lane gets macOS code 36.",
    "non_goals": [
      "Reading any other keychain item",
      "Changing the fix or the runner code",
      "Publishing or messaging anything"
    ],
    "note": "Proof run for the SSH-to-GUI fix. If it passes, the fix is verified end to end; if it returns code 36, the GUI routing did not apply and the fix needs rework.",
    "prior_work": [
      "Commit 8ddb688 routes GUI-flagged lanes outside Seatbelt as children of the gui/501 daemon.",
      "A one-shot GUI process read the key with exit code 0 (51 characters); the same command from a non-GUI SSH session returns code 36.",
      "Recent headless lanes record session: headless in boundary.json."
    ],
    "route": "lane",
    "simplify": "This is a minimal proof run: one shell command, report two numbers (exit code, length).",
    "who_can_do_it": "lane"
  },
  "interpretation": "The fix (8ddb688) routes GUI-flagged lanes outside Seatbelt as children of the gui/501 daemon. The mechanism is proven by a one-shot GUI process and by headless lanes recording session: headless. What is still unproven is a real runner lane with Needs GUI session = yes reading the key. This issue is that proof run: a minimal lane that reads the key and reports only the exit code and value length.",
  "never_contains": [
    "the ElevenLabs key value itself",
    "any keychain secret value"
  ],
  "owner": "aria",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "source": "SSH-to-GUI fix agent brief, Dec 9, 2026 (coordinator task from the Dec 9 voice-call order)",
        "text": "Verify live: run a real lane that needs the keychain (e.g. read the ElevenLabs key) through the fixed path and show it succeeds; show a lane that does not need it still runs."
      }
    ]
  },
  "title": "Verify GUI-session lane reads the brokered ElevenLabs key (ssh-gui fix proof)"
}
```
<!-- /vaults.issue/v1 -->

</details>

