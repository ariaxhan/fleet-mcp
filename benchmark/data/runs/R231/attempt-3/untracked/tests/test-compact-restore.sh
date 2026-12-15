#!/bin/bash
# Integration test: real Git and AgentDB, isolated projects, no remotes.
set -euo pipefail
PLUGIN_ROOT=$(cd "$(dirname "$0")/.." && pwd)
TEST_DIR=$(mktemp -d)
trap 'rm -rf "$TEST_DIR"' EXIT
export CLAUDE_PROJECT_DIR="$TEST_DIR/project"
export KERNEL_VAULTS="$CLAUDE_PROJECT_DIR"
mkdir -p "$CLAUDE_PROJECT_DIR/_meta/agents" "$TEST_DIR/other"
cd "$CLAUDE_PROJECT_DIR"
git init -q
git config user.email test@example.invalid
git config user.name Test
printf '_meta/\n' > .gitignore
git add .gitignore
git commit -qm initial
AGENTDB="$PLUGIN_ROOT/orchestration/agentdb/agentdb"
"$AGENTDB" init >/dev/null
"$AGENTDB" contract '{"goal":"Restore quoted context safely","constraints":"Keep scope"}' >/dev/null
"$AGENTDB" learn pattern 'Preserve all methodology' 'integration fixture' >/dev/null
printf 'test-agent\n' > _meta/agents/.current

# Clean Git tree exercises the early exit that previously skipped checkpoints.
printf '{"trigger":"auto"}' | bash "$PLUGIN_ROOT/hooks/scripts/pre-compact-commit.sh" >/dev/null
MARKER="$CLAUDE_PROJECT_DIR/_meta/.compact-marker"
test -s "$MARKER"
grep -q 'Restore quoted context safely' "$MARKER"
grep -q 'Preserve all methodology' "$MARKER"
grep -q '## Workflow' "$MARKER"
grep -q '## Recent Commits' "$MARKER"
test "$(sqlite3 _meta/agentdb/agent.db "SELECT count(*) FROM events WHERE event='compaction' AND json_extract(metadata,'$.restored')=0;")" = 1

# Another project must not consume this project's marker.
OUTPUT=$(CLAUDE_PROJECT_DIR="$TEST_DIR/other" bash "$PLUGIN_ROOT/hooks/scripts/post-compact-restore.sh")
test -z "$OUTPUT"
test -f "$MARKER"

# A separate process, launched from a different cwd, restores exactly once.
cd "$TEST_DIR"
OUTPUT=$(bash "$PLUGIN_ROOT/hooks/scripts/post-compact-restore.sh")
[[ "$OUTPUT" == *'## Context Restored After Compaction'* ]]
[[ "$OUTPUT" == *'Restore quoted context safely'* ]]
test ! -f "$MARKER"
OUTPUT=$(bash "$PLUGIN_ROOT/hooks/scripts/post-compact-restore.sh")
test -z "$OUTPUT"
test "$(sqlite3 "$CLAUDE_PROJECT_DIR/_meta/agentdb/agent.db" "SELECT count(*) FROM events WHERE event='compaction' AND json_extract(metadata,'$.restored')=1 AND json_extract(metadata,'$.had_active_contract')=1;")" = 1

# No database and no contract must still preserve methodology and restore.
export CLAUDE_PROJECT_DIR="$TEST_DIR/other"
export KERNEL_VAULTS="$CLAUDE_PROJECT_DIR"
cd "$CLAUDE_PROJECT_DIR"
git init -q
printf '{"trigger":"manual"}' | bash "$PLUGIN_ROOT/hooks/scripts/pre-compact-commit.sh" >/dev/null
OUTPUT=$(bash "$PLUGIN_ROOT/hooks/scripts/post-compact-restore.sh")
[[ "$OUTPUT" == *'No saved contract.'* ]]
[[ "$OUTPUT" == *'## Workflow'* ]]
test ! -f _meta/.compact-marker
printf 'PASS: compaction restoration, isolation, one-shot delivery, telemetry, missing DB\n'
