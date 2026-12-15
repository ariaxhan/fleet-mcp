#!/bin/bash
# Exercise the actual runner with failures before successful final statements.
set -u
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
framework=$(mktemp)
trap 'rm -f "$framework"' EXIT
sed '/^# === AgentDB Tests ===/,$d' "$SCRIPT_DIR/run-tests.sh" > "$framework"
source "$framework"

fail_first() {
  assert_equals expected wrong
  echo UNREACHABLE
  assert_equals ok ok
}
fail_middle() {
  assert_equals ok ok
  assert_contains haystack missing
  echo UNREACHABLE
}
fail_command() {
  false
  echo UNREACHABLE
}
pass_all() {
  assert_equals ok ok
  assert_contains haystack stack
}

report=$(
  run_test first fail_first
  run_test middle fail_middle
  run_test command fail_command
  run_test passing pass_all
  echo "COUNTS: $PASS_COUNT $FAIL_COUNT"
)
[[ "$report" == *"COUNTS: 1 3"* ]] || { echo "$report"; exit 1; }
[[ "$report" != *UNREACHABLE* ]] || { echo "$report"; exit 1; }
[[ $(printf '%s\n' "$report" | grep -c 'FAIL:') -eq 2 ]] || { echo "$report"; exit 1; }
