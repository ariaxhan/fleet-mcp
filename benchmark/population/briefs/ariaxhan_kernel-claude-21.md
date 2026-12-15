## Problem

Hooks have zero fault tolerance. One broken hook (e.g., detect-secrets hits an edge case) blocks ALL writes for the entire session. There is no retry, no degradation, no recovery.

## Solution

New file \`hooks/scripts/circuit-breaker.sh\` (~20 lines), sourced by each hook.

## Teardown Fix: Breaker Namespace

**Original (broken):** \`/tmp/kernel-breakers/\`
Cross-session leakage — breakers tripped by session A affect session B.

**Fixed:** Project-scoped breaker directory:
```bash
BREAKER_DIR="$PROJECT_ROOT/_meta/.breakers"
```

This is:
- Scoped to project (no cross-project leakage)
- Persistent across session restarts within same project (intentional — if a hook is broken, it stays broken)
- In .gitignore
- Cleaned up by \`agentdb health\` if user wants to reset

### Circuit Breaker Logic

```bash
BREAKER_DIR="$PROJECT_ROOT/_meta/.breakers"
mkdir -p "$BREAKER_DIR"
HOOK_NAME=$(basename "$0" .sh)
BREAKER_FILE="$BREAKER_DIR/$HOOK_NAME"

# Check if tripped
if [ -f "$BREAKER_FILE" ]; then
  TRIP_TIME=$(cat "$BREAKER_FILE")
  NOW=$(date +%s)
  if (( NOW - TRIP_TIME < 600 )); then
    exit 0  # Skip silently during cooldown
  else
    rm "$BREAKER_FILE"  # Cooldown expired, re-enable
  fi
fi

# Record failure (called in trap)
record_failure() {
  local COUNT_FILE="$BREAKER_DIR/${HOOK_NAME}.fails"
  local COUNT=$(( $(cat "$COUNT_FILE" 2>/dev/null || echo 0) + 1 ))
  echo "$COUNT" > "$COUNT_FILE"
  if (( COUNT >= 3 )); then
    date +%s > "$BREAKER_FILE"
    echo "CIRCUIT BREAKER: $HOOK_NAME disabled for 10min after $COUNT failures" >&2
    rm "$COUNT_FILE"
    # Telemetry (#30)
    agentdb emit hook "circuit_breaker_tripped" --meta "{\"hook\":\"$HOOK_NAME\",\"failures\":$COUNT}" 2>/dev/null || true
  fi
}
trap 'record_failure' ERR
```

## Telemetry Integration (#30)

Record breaker events:
- \`hook/circuit_breaker_tripped\` — which hook, how many failures
- \`hook/circuit_breaker_reset\` — cooldown expired, re-enabled

Surface in \`agentdb health\`: "Circuit breaker: detect-secrets tripped 2h ago (resets in 8min)"

## Done when

- [ ] circuit-breaker.sh created with project-scoped breaker directory
- [ ] Sourced by all hook scripts
- [ ] 3 consecutive failures trips the breaker (10 min cooldown)
- [ ] Auto-re-enables after cooldown
- [ ] Telemetry events recorded (#30)
- [ ] \`agentdb health\` shows breaker status
- [ ] .gitignore updated for .breakers/
- [ ] Test: simulate 3 failures, verify hook skips on 4th call
- [ ] Test: verify cooldown expiry re-enables hook