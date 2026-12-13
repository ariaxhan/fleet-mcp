Owner: Nexus Office chat

## Goal
Access the same Studio and MacBook screen-sharing path from native Office while retaining Classic.

## Approach
Interpretation: add a native Browse destination embedding the existing /desktops viewer; use light selection feedback for native navigation with an off switch.

## Acceptance
- [x] Native Browse opens /desktops and shows both discovered Macs; Classic remains accessible.
- [x] Native navigation has optional light haptics; simulator verification and signed phone delivery recorded separately.

<details>
<summary>Original requests and provenance</summary>

Source: Current Office chat user message, relayed as Aria asks, 2026-12-06; original native event ID unavailable.

> can we add the screen sharing for studio + macbook to the current version (v2) from the classic office (v1)? i like that we can still access the classic one dont change that just make it so i can do it from this version as well. same path just another frontend. and also put in some haptics similar to the classic one. just make it appropriate for the v2 style.

Text SHA256: `0ea094adb8a55da24bcd7e8ce4de01c07307a7305bf9994c81edf9b75f2942c0`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
v2 means the native SwiftUI Office shell; preserve Classic and reuse existing discovery, authentication and viewer.

### Artifacts
- docs/remote-desktop.md

### Evidence
- Implementation 27adffa and verification receipt 9c57dd8 landed on origin/main.
- 319 runner tests passed. ios/build/desktops-1516-release.xcresult passed 2 native tests; stronger Classic loaded-content test passed in desktops-1516-classic-retry.xcresult. Screenshots inspected.
- Signed build40 from clean archive of 27adffa installed on paired iPhone. output/1516/phone-install.log and phone-apps-after.log confirm app.nexusoffice.Mobile 1.0.0/build40. IPA SHA256 6d62d33689eed7c23052c3374f30631d00c46adc2b1853c3cf3f022e475e9b4c.
- Mac desktop app deployment remains blocked by unrelated dirty files; /tmp/office-1516-final-end.log records TASK_SUCCESS / DELIVERY_BLOCKED. No physical haptic-feel or logged-in framebuffer test claimed. See docs/remote-desktop.md.

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": true,
      "text": "Native Browse opens /desktops and shows both discovered Macs; Classic remains accessible."
    },
    {
      "done": true,
      "text": "Native navigation has optional light haptics; simulator verification and signed phone delivery recorded separately."
    }
  ],
  "approach": "Interpretation: add a native Browse destination embedding the existing /desktops viewer; use light selection feedback for native navigation with an off switch.",
  "artifacts": [
    "docs/remote-desktop.md"
  ],
  "dependencies": [],
  "evidence": [
    "Implementation 27adffa and verification receipt 9c57dd8 landed on origin/main.",
    "319 runner tests passed. ios/build/desktops-1516-release.xcresult passed 2 native tests; stronger Classic loaded-content test passed in desktops-1516-classic-retry.xcresult. Screenshots inspected.",
    "Signed build40 from clean archive of 27adffa installed on paired iPhone. output/1516/phone-install.log and phone-apps-after.log confirm app.nexusoffice.Mobile 1.0.0/build40. IPA SHA256 6d62d33689eed7c23052c3374f30631d00c46adc2b1853c3cf3f022e475e9b4c.",
    "Mac desktop app deployment remains blocked by unrelated dirty files; /tmp/office-1516-final-end.log records TASK_SUCCESS / DELIVERY_BLOCKED. No physical haptic-feel or logged-in framebuffer test claimed. See docs/remote-desktop.md."
  ],
  "goal": "Access the same Studio and MacBook screen-sharing path from native Office while retaining Classic.",
  "interpretation": "v2 means the native SwiftUI Office shell; preserve Classic and reuse existing discovery, authentication and viewer.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Current Office chat user message, relayed as Aria asks, 2026-12-06; original native event ID unavailable.",
      "text": "can we add the screen sharing for studio + macbook to the current version (v2) from the classic office (v1)? i like that we can still access the classic one dont change that just make it so i can do it from this version as well. same path just another frontend. and also put in some haptics similar to the classic one. just make it appropriate for the v2 style."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Open Mac screen sharing from native Office with light haptics"
}
```
<!-- /vaults.issue/v1 -->

</details>

