## Problem

Three related bugs in session lifecycle hooks:

### 1. Silent push failures
`session-end.sh` and `pre-compact-commit.sh` both use \`git push 2>/dev/null || true\`. If push fails (offline, auth expired, etc.), commits exist locally but never reach remote. No warning. Next session on another machine starts from stale state.

### 2. Silent rebase conflicts
`session-start.sh` uses \`git pull --rebase 2>&1 || true\`. A rebase failure could leave the repo in a conflicted state with zero indication. Subsequent work builds on a broken base.

### 3. No unpushed commit detection
Session-start doesn't check \`git log origin/HEAD..HEAD\`. If a previous session failed to push, the user has no idea.

## Fix

```bash
# session-end.sh / pre-compact-commit.sh — replace git push || true with:
if ! git push 2>/dev/null; then
  echo "**WARNING: Push failed.** Changes committed locally only."
  "$AGENTDB" learn gotcha "push failed at session-end" "branch: $BRANCH" 2>/dev/null || true
fi

# session-start.sh — add rebase failure warning:
if ! git pull --rebase 2>&1; then
  echo "## WARNING: Rebase conflict detected"
  echo "Run: git rebase --abort OR resolve conflicts manually"
fi

# session-start.sh — add unpushed commit detection:
UNPUSHED=$(git log origin/HEAD..HEAD --oneline 2>/dev/null | wc -l)
[ "$UNPUSHED" -gt 0 ] && echo "## $UNPUSHED unpushed commits from previous session"
```

## Done when

- [ ] Push failures logged to AgentDB + output warning
- [ ] Rebase failures output clear warning instead of silent swallow
- [ ] Session-start warns about unpushed commits from previous sessions
- [ ] Tests for push failure and rebase failure paths