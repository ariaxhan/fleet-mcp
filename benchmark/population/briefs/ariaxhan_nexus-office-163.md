**Small nexus/work.py fix.**

- `_settle` records every HELD pending with `retry_at = now + 3600`.
- For `reason == in_review` the reviewer flight is chained immediately, but if that process dies, `_run_task` backs off one hour before `tower_review` resumes it.
- Fix: in_review pending uses a short retry (e.g. 60s); other HELD reasons keep 3600.
- Accept: one-line change in `nexus/work.py`; python test suite green.