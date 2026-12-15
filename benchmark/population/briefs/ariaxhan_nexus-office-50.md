👀 in review — fixed on main (`7c1a298`), needs your eyes on the pictures.

**In one line:** the visible harness is correctly refused to an unattended lane, so the lane shipped visual changes it had never looked at.

| | |
|---|---|
| Now | `./scripts/shoot.sh --offscreen`, no tty and no consent needed |
| How | window ordered to the back, never key, never activated, cursor untouched |
| Capture | ScreenCaptureKit composites this app's windows only |
| Proven | 15/15 framings written headless, sheet included, 2880x1674 |

**Need**
- [ ] confirm a lane run never disturbs you while you work

<details><summary>Findings</summary>

- `CGWindowListCreateImage` and `...FromArray` are **unavailable**, not merely deprecated, on macOS 26. The first option in the original plan cannot be built.
- `screencapture -R` is unusable here: a screen region photographs whatever is in front of the office.
- Every window the app owns is composited, not just the main one, which keeps the property the region capture bought: a sheet is its own window, so a main-window-only capture shows the gate framing with no gate in it.
- The filter renders the windows, not the screen behind them, so the picture is requested at the window's own size and never cropped.
- The visible path keeps its gate; the refusal now names `--offscreen`.
- `tests/test_shoot_safety.py`: 4 tests, visible path still refused with and without the env var.
</details>