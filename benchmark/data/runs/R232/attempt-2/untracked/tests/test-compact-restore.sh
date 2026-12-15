#!/bin/bash
# End-to-end hooks in separate processes with real Git and AgentDB.
set -euo pipefail
PLUGIN_ROOT=$(cd "$(dirname "$0")/.." && pwd)
TEST_ROOT=$(mktemp -d /private/tmp/kernel-compact-test.XXXXXX)
trap 'rm -rf "$TEST_ROOT"' EXIT
export CLAUDE_PROJECT_DIR="$TEST_ROOT/project"
export KERNEL_VAULTS="$TEST_ROOT/vaults"
mkdir -p "$CLAUDE_PROJECT_DIR" "$KERNEL_VAULTS"
AGENTDB="$PLUGIN_ROOT/orchestration/agentdb/agentdb"
mkdir -p "$KERNEL_VAULTS/_meta/agentdb"
# Load schema directly: agentdb init currently fails for plugin paths with spaces.
sqlite3 "$KERNEL_VAULTS/_meta/agentdb/agent.db" < "$PLUGIN_ROOT/orchestration/agentdb/schema.sql" >/dev/null
for migration in "$PLUGIN_ROOT"/orchestration/agentdb/migrations/*.sql; do
    sqlite3 "$KERNEL_VAULTS/_meta/agentdb/agent.db" < "$migration" >/dev/null
done
(cd "$KERNEL_VAULTS" &&
 "$AGENTDB" contract '{"goal":"restore test contract"}' >/dev/null &&
 "$AGENTDB" learn pattern 'restore test learning' 'test evidence' >/dev/null)
cd "$CLAUDE_PROJECT_DIR"
git init -q
git config user.email test@example.com
git config user.name Test
printf '_meta/\n' > .gitignore
printf 'Project-specific instructions\n' > CLAUDE.md
git add .
git commit -qm initial
HOOKS="$PLUGIN_ROOT/hooks/scripts"
# No marker: no output, and no database or directories created.
[ -z "$(bash "$HOOKS/post-compact-restore.sh" <<<'{}')" ]
[ ! -d _meta ]
bash "$HOOKS/pre-compact-commit.sh" <<<'{"trigger":"manual"}' >/dev/null
[ -f _meta/.compact-marker ]
grep -q 'restore test contract' _meta/.compact-marker
grep -q 'restore test learning' _meta/.compact-marker
grep -q 'Project-specific instructions' _meta/.compact-marker
grep -q 'READ → CLASSIFY' _meta/.compact-marker
# A different project must not consume this project's marker.
mkdir "$TEST_ROOT/other"
[ -z "$(CLAUDE_PROJECT_DIR="$TEST_ROOT/other" bash "$HOOKS/post-compact-restore.sh" <<<'{}')" ]
[ -f _meta/.compact-marker ]
RESTORED=$(bash "$HOOKS/post-compact-restore.sh" <<<'{}')
[[ "$RESTORED" == *'Context Restored After Compaction'* ]]
[[ "$RESTORED" == *'restore test contract'* ]]
[ ! -f _meta/.compact-marker ]
[ -z "$(bash "$HOOKS/post-compact-restore.sh" <<<'{}')" ]
DB="$KERNEL_VAULTS/_meta/agentdb/agent.db"
[ "$(sqlite3 "$DB" "SELECT count(*) FROM events WHERE event='compaction';")" = 2 ]
[ "$(sqlite3 "$DB" "SELECT group_concat(json_extract(metadata, '$.restored')) FROM events WHERE event='compaction';")" = '0,1' ]
[ "$(sqlite3 "$DB" "SELECT count(*) FROM events WHERE event='compaction' AND json_extract(metadata, '$.had_active_contract')=1;")" = 2 ]
# Restoration still works without AgentDB.
rm -rf "$KERNEL_VAULTS/_meta/agentdb"
bash "$HOOKS/pre-compact-commit.sh" <<<'{}' >/dev/null
[[ "$(bash "$HOOKS/post-compact-restore.sh" <<<'{}')" == *'READ → CLASSIFY'* ]]
[ ! -f _meta/.compact-marker ]
printf 'Compaction restoration tests passed\n'
