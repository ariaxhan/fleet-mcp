#!/bin/zsh
# Pilot (UNPROVEN) paired CLI-only vs Fleet MCP measurement. One model, one run per cell, read-only tasks.
# Usage: pilot-measure.sh OUTDIR   (run from the canonical fleet-mcp checkout so agentdb finds its DB)
out="$1"; mkdir -p "$out"
tasks=(
 "33|Read fleet-mcp issue #33 (title, body, latest comments) and recall any lessons relevant to preregistration or the benchmark freeze. Reply with a 5 line summary of the issue state and the titles of the most relevant lessons."
 "55|Read fleet-mcp issue #55 (title, body, latest comments) and recall any lessons relevant to deploy, CI or wrangler failures. Reply with a 5 line summary of the issue state and the most relevant lessons."
 "20|Read fleet-mcp issue #20 (title, body, latest comments) and recall any lessons relevant to recall ranking or freshness. Reply with a 5 line summary of the issue state and the most relevant lessons."
)
cli='Use only the gh CLI (gh issue view N -R ariaxhan/fleet-mcp --comments) and the agentdb CLI (agentdb recall "<terms>"). Do not use any mcp__ tool.'
mcp='Use only the Fleet MCP tools mcp__fleet__issue_get and mcp__fleet__recall_query (repo ariaxhan/fleet-mcp; if recall returns freshness_unmet retry once with allow_stale true). Do not use gh or agentdb.'
for t in $tasks; do
 n="${t%%|*}"; p="${t#*|}"
 for arm in cli mcp; do
  [ $arm = cli ] && rule="$cli" && deny='mcp__fleet__*' || { rule="$mcp"; deny='Bash(gh:*) Bash(agentdb:*)'; }
  env -u CLAUDE_CONFIG_DIR -u CLAUDECODE ~/.local/bin/claude-token -p --model claude-sonnet-5-5 --output-format stream-json --verbose --permission-mode bypassPermissions \
    --disallowedTools ${=deny} -- "$p $rule" < /dev/null > "$out/task$n-$arm.jsonl" 2> "$out/task$n-$arm.err"
 done
done
