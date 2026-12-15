## Problem
Minor sessions set minor_purge_at (24h). Stage exists in sweep.js. Verify cron runs hourly in prod.

## Tasks
- wrangler tail our4cuts-cron at top of hour
- Fixture: minor session past window → photo removed + PII nulled
- Aria decision: consent says deleted vs INV-ARCHIVE archives photos

## Files
cron-worker/, functions/api/cron/sweep.js