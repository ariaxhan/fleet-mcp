## Symptom

Every Codex session prints this at startup:

```
clamping SessionEnd hook timeout to 3s in .../kernel/9.2.0/hooks/hooks.json
```

KERNEL binds `session-end.sh` with `"timeout": 210`. Codex enforces **3**. The declared budget is 70x the real one.

## Why 210 exists

`session-end.sh` runs the project's entire test suite through `test-gate.sh` whenever real source changed:

```bash
if [ -n "$CODE_CHANGED" ] && [ -f "$(dirname "$0")/test-gate.sh" ]; then
    if bash "$(dirname "$0")/test-gate.sh" "$PROJECT_ROOT" >/dev/null 2>&1; then
```

This repo's own suite is 446 tests and takes ~1m42s in CI. On Codex it gets 3 seconds, so it is killed every time. The red-suite detection mechanism, `_meta/.test-status`, and `_meta/plans/tests-red.md` are all dead on Codex.

`agentdb write-end` is early in the script (line ~35) so it does survive. Everything after the gate does not.

## The truthfulness problem

This is the failure mode `governance/hosts.json` exists to prevent. Its own header says:

> supported_lifecycle_events is a claim about the HOST, not about Kernel. It must be backed by the evidence named in verified_by. Adding an event here without evidence is how a false parity claim gets shipped.

Codex lists `SessionEnd` as supported with no qualification, and `docs/kernel-9/HOST-CAPABILITIES.md` renders it as:

```
| SessionEnd | yes | yes |
```

A flat yes. "Supported" and "supported with a 3-second ceiling that kills our binding" are not the same claim, and the generated capability report is the one artifact that promised to tell the difference.

## Evidence

Clamp string extracted from the shipped Codex binary (`codex-cli 0.147.0`):

```
$ strings -a <codex> | grep -i clamping
$clamping SessionEnd hook timeout to
```

The clamp is SessionEnd-specific. No other lifecycle event has one.

## What a fix has to do

1. Stop pretending the 210s binding holds on Codex. Either split the slow work out of the SessionEnd path on that host, or bind the gate where it actually has time.
2. Model per-host timeout ceilings in `governance/hosts.json` so the generator cannot emit a timeout the host will silently overrule.
3. Make `HOST-CAPABILITIES.md` say "yes, capped at 3s" rather than "yes".
4. A test that fails if any generated binding declares a timeout above a host's known ceiling.