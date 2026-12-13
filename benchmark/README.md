# Benchmark: environment and commands

Everything here is runnable from a fresh clone. Nothing in this file runs the experiment: the preregistered
pilot and confirmatory runs (fleet-mcp#34 and later) stay gated on `bench-prereg-v1`. Suite outputs are fixture
results labeled `selftest`, never measured savings. Boundary tests use synthetic excluded identifiers
(`synthetic/excluded`) and never contact excluded systems.

## Environment (pinned)

| Dependency | Version | Source |
|---|---|---|
| Node | 22 or newer (uses `node:sqlite`; verified on v22.23.3) | `package.json` engines |
| npm packages | exact tree in `package-lock.json` (tsx ~4.20, typescript ~5.9, wrangler 4.173.1, @cloudflare/puppeteer ^2) | `npm ci` |
| Python | 3.12 (verified 3.12.15), standard library only | harness, replays, e2e suite |
| git | any recent | harness creates throwaway worktrees |

Fresh setup: `git clone <repo> && cd fleet-mcp && npm ci`. No credentials, network, browser or Cloudflare account
is needed after `npm ci`.

## The seven new suites

One command runs all of them: `benchmark/suites/run.sh` (about 1 minute; exit code 1 if any check fails).
One suite: `benchmark/suites/run.sh cache`, or directly `npx tsx benchmark/suites/<name>.suite.ts` (TypeScript suites)
and `python3.12 benchmark/suites/e2e.suite.py`.

| Suite | Entry point | What it exercises |
|---|---|---|
| cache | `benchmark/suites/cache.suite.ts` | per-class TTLs at the boundary, prefix invalidation, namespace isolation, identity-hash completeness (each component), stored-result hit, forced rerun, version miss, single-flight lease and stale-fence rejection, cold-condition empty stores |
| freshness | `benchmark/suites/freshness.suite.ts` | freshness decision table (fresh, stale, `freshness_unmet`), new doc version served rather than a stale copy, stale expected-version write rejected, change feed cursor advance and explicit 410 on expiry, latest observation wins over arrival order |
| resume | `benchmark/suites/resume.suite.ts` | worker death and supersession, zombie write rejected by fence, idempotent retries, resume from the prior checkpoint, pinned-version change flagged and never substituted, partial labeling, cancelled attempt, outbox recovery after delivery failure, `wait_id` surviving a hub restart |
| faults | `benchmark/suites/faults.suite.ts` | expired, missing, unknown, malformed, revoked and mid-run-expiring credentials, missing capability, connector offline, stale probe never `go`, GitHub 200/401/403/500/network error/mid-run expiry, no secret or provider text in any response, redirects refused |
| render | `benchmark/suites/render.suite.ts` | queue and durable completion, idempotency, browser reuse with isolated contexts, dedup by screenshot hash, identity change, input validation, capacity, revocation, failure and data-loss labeling, six deadline phases, cancel, principal isolation, daily quota. One check is PENDING by design (real Browser Rendering is evidenced by the G2 production probe, not re-run), so its verdict is CONDITIONAL |
| cross-side | `benchmark/suites/cross-side.suite.ts` | Context x State (pin, change, resume), brief history across revision, Verify x cache, REST and MCP returning the same verification record, doc via REST and MCP, preflight gating an attempt start, excluded identifiers rejected on every surface |
| e2e | `benchmark/suites/e2e.suite.py` | the real harness (plan, run, capture, score) over six synthetic controlled tasks and both arms with the deterministic fake agent: seeded plan, with-arm refused before `bench-prereg-v1`, cold-cache receipts, unique threads and worktrees, programmatic outcome verifier, scoring, byte-identical rescoring, selftest excluded from real scoring, missing raw data surfaced, zero-event bound, non-inferiority power limit |

Each run writes `benchmark/suites/results/<suite>.json` (every check with expected and observed values, Node or
Python version, verdict) and `<suite>.sha256`. Verdicts follow the model-familiarity-engine rule: any failed hard
check is NOT CERTIFIED, a pending check gives CONDITIONAL, otherwise CERTIFIED. A committed copy of the last run is the
preserved raw output; rerunning overwrites it with the same checks (values are deterministic; only the recorded runtime
version can differ).

## Existing components (documented commands)

| Component | Command | Notes |
|---|---|---|
| Harness self-tests | `python3.12 -m unittest tests/bench_harness_test.py` | fake agent, temp git repo |
| Harness plan, run, score | `python3.12 benchmark/harness/fleetbench.py plan\|run\|confirm-tokens\|score --help` | `run` refuses a with arm until the `bench-prereg-v1` tag exists |
| Task pool | `benchmark/tasks/README.md` (steps 1 to 4) | steps 2 to 4 reproduce byte-identically from committed `candidates.json` |
| Replays R1 to R7 | `benchmark/replays/run_all.sh` | mechanism upper bounds; reads Studio transcripts under `~/.codex` and `~/.claude`, so a machine without them cannot regenerate the committed `results/R*.json`; the committed files are the archived inputs and outputs. Do not commit a rerun's output over them without recording the new input hash |
| Archive | `python3 tests/archive.py` | hash-chained index, restore drill |
| Worker tests | `npm test` | includes the Python migration and archive tests |

## Reuse matrix

`benchmark/reuse-matrix.md`.
