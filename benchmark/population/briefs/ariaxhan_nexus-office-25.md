❓ **Needs a decision** before it starts: the de-risk CLI result decides whether the rest is scheduled

**In one line:** a bot gets hands on the Mac, every click goes through the gate, and one hotkey stops it.

| | |
|---|---|
| First | a 200-line Swift CLI: screenshot, downscale, ask Claude for a named button in TextEdit and in Slack, click without stealing focus |
| Then | a harness tool `computer` on Anthropic's `computer_toolset_20260801` over a thin Quartz + `cliclick` actuator |
| Always | the app shows "You're in control" with the live screenshot; menu-bar stop, global hotkey, and any physical mouse movement abort |
| Usable when | "open TextEdit, type hello, save it" runs with Aria watching and Cmd-Shift-Esc stops it mid-run |
| Effort | 3 hours for the CLI, then about 30, re-estimated after the CLI |

```mermaid
flowchart LR
  H[harness tool computer] -->|every action| G[gate]
  G --> A[actuator<br/>screenshot · click · type]
  A --> Mac[the screen]
  K[kill switch<br/>hotkey · menu bar · mouse moved] -.->|abort outside the loop| H
```

**Build**
- [ ] De-risk CLI, both apps, or stop here and report
- [ ] Harness tool and executor; one tool, no new daemon
- [ ] Gate on every action; step and dollar budget per run; secure-input check before typing
- [ ] Kill switch that does not go through the agent's chat loop
- [ ] Doctor screen: Screen Recording, Accessibility, Input Monitoring, Automation, live
- [ ] Later and adaptive, not scheduled: unattended runs in a VM, "watch me once" recording

**Check**
- [ ] the TextEdit task above, watched
- [ ] moving the mouse during a run aborts it within one action

<details><summary>Proof</summary>

Harness has zero screen capability today: the only `osascript` call is a notification (`events.py:110-137`). Tool docs: Anthropic computer-use tool, `computer_toolset_20260801`. Permissions attach to the app bundle, not to Terminal. OpenClaw incident where an agent ignored chat stop commands is the reason the kill switch lives outside the loop.
</details>
