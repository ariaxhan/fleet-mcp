## Symptom

In a git repo that has been `git init`ed but has **zero commits**, two lifecycle hooks die immediately:

```
session-start.sh           exit=128
pre-compact-commit.sh      exit=128
session-end.sh             exit=0
```

Exit 128 is git's "fatal". The whole SessionStart context injection (AgentDB recall, memory, code map, preflight) never reaches the agent, and the PreCompact checkpoint never runs.

## Cause

Both scripts run `set -eo pipefail`, then call a bare `git rev-parse HEAD`. In a repo with no commits that fails, and `set -e` kills the script.

In `session-start.sh`:

```bash
_KERNEL_RUNTIME_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}/_meta/.runtime"
mkdir -p "$_KERNEL_RUNTIME_DIR" 2>/dev/null && \
  git rev-parse HEAD > "$_KERNEL_RUNTIME_DIR/session-start-sha" 2>/dev/null
```

`2>/dev/null` hides the message but not the exit status, and `git rev-parse` is the last command of the `&&` list, so its failure propagates.

## Why it is a class, not an instance

Four hooks run under `set -e` and call git without guarding: `session-start.sh`, `session-end.sh`, `pre-compact-commit.sh`, `github-integration.sh`. Two of them bite today. The fix should cover the pattern, not just the two call sites, and the regression test should exercise a zero-commit repo against every `set -e` hook.

## Repro

```bash
mkdir /tmp/fresh && cd /tmp/fresh && git init -q
echo '{"session_id":"p","cwd":"/tmp/fresh"}' | \
  CLAUDE_PLUGIN_ROOT=<plugin> sh -c '<plugin>/hooks/scripts/session-start.sh'; echo $?
# 128
```

## Impact

Every brand-new project. The first session in a fresh repo is exactly when orientation context matters most, and it is exactly the session that gets none.