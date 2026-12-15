🔧 **Ready to build**

**In one line:** most shell tests in `tests/run-tests.sh` cannot fail on the defect they name, because bash grades a function by its last statement and the asserts before it are ignored.

| | |
|---|---|
| Who it hits | anyone trusting a green `run-tests.sh` |
| Seen | 2026-08-27: the five new #226 tests stayed green with their rules deleted; two asserts already fail silently today |
| Effort | one line in `run_test`, then fix whatever it exposes |

```mermaid
flowchart LR
  A[test fn: assert_A; assert_B; assert_C] --> B[bash returns C's status only]
  B --> C[A or B fails, prints nothing, test PASS]
```

**What I need**
- [ ] Make `run_test` run the function under `set -e` (or add `|| return 1` after every assert)
- [ ] Fix the two asserts that already fail silently and any others the change exposes

<details><summary>Proof</summary>

Found by the blind instrument-breaker on PR #228. Method: seed the defect in a scratch copy (delete the rule under test), re-run; the test printed PASS with a hidden `FAIL:` line in its captured output. Reproduced for R6, R2b, R14 and the syntax-coach anchor; the five #226 tests were then rewritten with `|| return 1` and each turned red on its seed.

Pre-existing silent failures on `main` at cb84dd4: `tests/run-tests.sh:1239`, the asserts `should contain 'Tier 2+: create an AgentDB contract'` and `'surgeon'`. The verifier counted 57 functions with the same shape.

CHECK: `bash tests/run-tests.sh 2>&1 | grep -c 'FAIL:'` must equal the number of red tests, not exceed it.
</details>
