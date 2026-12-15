Origin: rot-watch 2026-10-18. `Source Live Drift` (`.github/workflows/source-live.yml`, daily cron on macos-15) has ended `startup_failure` every day since at least 2026-11-05 (latest run 43986390221, path `BuildFailed`), so the source-contract audit (`npm run test:sources:live`) has not run. `verify.yml` last succeeded 2026-10-30.

## Acceptance
- [ ] Root cause of the startup_failure is identified (workflow syntax, runner image, or account Actions limits) and stated in a comment
- [ ] Fixed so a `workflow_dispatch` run of Source Live Drift starts and completes
- [ ] Any real source-contract drift it then reports is fixed or filed as its own issue

SURFACE OF RECORD: https://github.com/ariaxhan/paper-rooms/actions/workflows/source-live.yml
