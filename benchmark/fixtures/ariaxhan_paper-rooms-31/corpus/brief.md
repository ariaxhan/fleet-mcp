Origin: PR #11 blind review (M2), reproduced four times: `.claude/hooks/block-local-browsers.sh:11` greps the whole command text for three trigger substrings (see that line), so it blocks file reads and issue bodies that merely quote them, while node runs of other e2e entry points launch a local browser unblocked.

## Acceptance
- [ ] The hook blocks on execution shape (node/npx invoking a `tests/e2e/` script, or a browser binary), not on substrings anywhere in the command
- [ ] Every e2e script carries the in-file "not CI, exit 2" guard, enforced by a lint/test
- [ ] Both directions proven with recorded hook runs: a read of an e2e file passes; a direct local e2e launch is blocked

SURFACE OF RECORD: hook test output in the PR (no visible web surface).
