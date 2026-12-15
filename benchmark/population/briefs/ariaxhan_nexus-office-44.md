🔧 ready to build

**In one line:** every preference is currently a keystroke nobody can find, and none of them survive a relaunch.

| | |
|---|---|
| Opens from | a visible gear, not a shortcut |
| Holds | layout preset · which panes show · desk sort/filter · desk colour overrides |
| Persist | `UserDefaults` |
| Depends on | #43 (sort/filter) · #41 (presets, colours) |

**Need**
- [ ] settings test runs in an isolated suite (a shared `UserDefaults` leaks between tests)
- [ ] a framing in `scripts/shoot.sh`, or it is a screen nobody will ever look at

<details><summary>Note</summary>

`npm run shot` writes fifteen framings; a new screen with no framing is a screen no lane can catch a regression in. Unattended runs use `./scripts/shoot.sh --offscreen`.
</details>