## Problem

After context compaction, agents retry the exact same broken thing repeatedly. The errors table already captures failures, but nothing reads them intelligently.

## Solution

Add to session-start.sh (5 lines of SQL):
```bash
HOTSPOTS=\$(sqlite3 \"\$DB\" \"
  SELECT file, COUNT(*) as fails, MAX(error) as last_error
  FROM errors
  WHERE ts > datetime('now', '-1 hour') AND file != ''
  GROUP BY file HAVING fails >= 2
  ORDER BY fails DESC LIMIT 3;
\")
[ -n \"\$HOTSPOTS\" ] && echo \"## Error Hot Spots (CAUTION)\" && echo \"\$HOTSPOTS\"
```

**Prerequisite:** Issue #19 (fix capture-error.sh) must land first so errors actually get captured.

## Impact

Stops the \"retry the exact same broken thing 5 times\" loop. The data is already there — just nobody reads it predictively.

## Done when

- [ ] Session-start shows error hot spots (files that failed 2+ times in last hour)
- [ ] Output only appears when hot spots exist (no noise on clean sessions)
- [ ] Depends on #19 being fixed first