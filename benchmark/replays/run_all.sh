#!/bin/sh
# Runs replays R1-R7 deterministically; results in benchmark/replays/results/R*.json
set -e
cd "$(dirname "$0")"
for r in r1_exemplar r2_issue_context r3_verify r4_fleet_status r5_handoff r6_brief r7_recall; do
  python3 "$r.py" >/dev/null
done
ls results
