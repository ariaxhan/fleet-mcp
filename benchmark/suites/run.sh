#!/bin/sh
# Runs all seven benchmark suites from a fresh checkout. Usage: benchmark/suites/run.sh [suite ...]
# Prereqs: node >= 22 (node:sqlite), npm, python3.12, git. No network, credentials or browser needed after `npm ci`.
set -e
cd "$(dirname "$0")/../.."
[ -d node_modules ] || npm ci
SUITES=${*:-"cache freshness resume faults render cross-side e2e"}
rc=0
for s in $SUITES; do
  if [ "$s" = e2e ]; then python3.12 benchmark/suites/e2e.suite.py >/dev/null && echo "e2e: ok" || { echo "e2e: FAILED"; rc=1; }
  else npx tsx benchmark/suites/$s.suite.ts 2>&1 | grep -v "ExperimentalWarning\|trace-warnings" | tail -1; [ "$(python3.12 -c "import json;print(json.load(open('benchmark/suites/results/$s.json'))['counts']['fail'])")" = 0 ] || rc=1
  fi
done
python3.12 - <<'PY'
import json,glob
for p in sorted(glob.glob("benchmark/suites/results/*.json")):
    d=json.load(open(p)); print(f"{d['suite']:<11} {d['verdict']:<14} pass={d['counts']['pass']} fail={d['counts']['fail']} pending={d['counts']['pending']}")
PY
exit $rc
