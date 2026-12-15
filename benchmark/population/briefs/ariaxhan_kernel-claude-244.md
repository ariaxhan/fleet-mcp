🔧 ready to build

The released Claude hook manifest still invokes 15 scripts deleted by the 9.10.0 simplification.

**Why:** every matching hook event can fail with command-not-found after the release claimed those mechanisms were removed.

- Make `hooks/hooks.json` reference only shipped executable scripts
- Preserve the retained boundaries: secret detection, safe auto-approval, session banner, compact restore
- Add one manifest-to-files parity check
- Run an installed 9.10.x payload and prove every declared command resolves
- Release and update the live Claude runtime

Observed missing references include `guard-config.sh`, `validate-structure.sh`, `session-end.sh`, and 12 others.