## What should be built?

Claude Code shipped an experimental **Code Mode** in v2.1.323 (Nov 12, 2026; env var
`CLAUDE_CODE_EXPERIMENTAL_CODE_MODE`): instead of N separate tool-call round trips, Claude
writes a JavaScript script that chains the calls, filters results in-script, and returns only
what the model needs next. Independent measurements report real-world session tool-call context
dropping from ~24,600 to ~11,100 tokens with it on. Per-call `PreToolUse` hooks and permission
rules still apply to every call made from inside the script, so none of KERNEL's hook-based
safety invariants (I0.15) are weakened by enabling it.

KERNEL's own `<speed>` rule (governance/kernel.md.tmpl) already measured this exact cost from the
other side — 14,713 tool-call gaps, mean 9.8s, "every merged call is ~10s back" — and currently
prescribes only manual batching ("Batch independent calls... in ONE message"). Code Mode is a
native mechanism aimed at the same problem with a larger measured win, and KERNEL isn't using or
documenting it anywhere (grepped the repo, zero hits for "code mode").

Action: pilot it before prescribing it. Run a throwaway session with
`CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1` on a Read/Grep-heavy batched task kernel does often (e.g.
a scout sweep), compare tool-call context before/after. If the win holds, add guidance to the
`<speed>` rule and to `hooks/scripts/session-start.sh` — session-start.sh is the actual ambient
context delivery point for plugin installs, since CLAUDE.md itself is explicitly NOT loaded for
plugin users (see the file's own header note). Document the opt-in env var and its one caveat
(still experimental/off-by-default upstream, still per-call-hook-gated) in docs/daily-use.md.

## Files likely affected

- governance/kernel.md.tmpl (`<speed>` section)
- hooks/scripts/session-start.sh
- docs/daily-use.md

## Scope

Small (1-2 files)

## Done when

- [ ] A pilot session with Code Mode enabled on a representative batched-read task shows a
      measured tool-call context reduction (paste actual before/after numbers, not an estimate)
- [ ] `<speed>` rule and session-start.sh updated with Code Mode guidance, gated on the pilot
      showing a real win — don't prescribe it on the strength of the vendor's numbers alone
- [ ] docs/daily-use.md documents the env var and the safety caveat

## Additional context

Sources: Code Mode shipped Claude Code 2.1.323, Nov 12 2026 (dataconomy.com/2026/11/19,
marktechpost.com/2026/11/17, dev.to/raxxostudios "Claude Code 2.1.323 Adds Code Mode"). It is
experimental and off by default upstream — this issue is "evaluate and pilot," not "adopt
unconditionally."
