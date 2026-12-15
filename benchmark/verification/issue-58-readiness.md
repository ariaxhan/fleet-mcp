# Executable freeze-input readiness, issue #58

Date: 2026-12-15 UTC. Status: INPUTS READY (60 of 60 executable tasks), NOT FROZEN. Superseded earlier text below that says one manifest is ready describes the 2026-12-14 audit of the v1 pool; #59, #60 and #61 later recovered the amended pool.

This receipt supplies integration work for #33 and records the remaining source
recovery in [#59](https://github.com/ariaxhan/fleet-mcp/issues/59). It makes no
efficacy claim and authorizes no benchmark execution. No benchmark agent arm,
pilot, preregistration tag, or publication was produced by this work. Harness
unit tests use synthetic fake agents and are excluded from real scoring.

## Task inputs

`benchmark/tasks/source-recovery.json` records the audit of all 60 selected
briefs and source outcome objects. One executable manifest is ready and 59 are
incomplete. The source receipt records 20 titles with live-effect risk markers;
those markers are an audit aid, not a complete safety classifier or an automatic
selection rule. Every original pool row and brief is preserved.

The recovered `ariaxhan/oss-contrib#7` manifest uses immutable pre-index commit
`f09ceed3716e4b865343f4041a6655d5d50c5392`. Its verifier derives required links
from source record filenames, not completed README bytes. Independent inspection
of the two immutable source trees reproduced the old-fails/new-passes receipt
in `benchmark/tasks/records-index-oracle-receipt.json`. Its baseline memory is a
new documented empty AgentDB export, shared by both arms. It is not historical
memory. `clean-memory-receipt.json` records an isolated restore with zero
learnings. The treatment corpus contains only the original shared brief, not
the completed outcome. These choices are provisional protocol inputs for #33.

```
python3.12 benchmark/tasks/preflight.py --source-root /Users/slowember/VaultsInternal/CodingVault --output benchmark/tasks/source-recovery.json
python3.12 benchmark/harness/readiness.py --output benchmark/verification/issue-58-readiness.json
```

Both commands intentionally exit 1 while the pool is incomplete. That result
is not a passing acceptance check. The second receipt hashes the actual files
and names every incomplete task. #59 owns safe source recovery, independent
oracles, and independently reviewed pre-freeze eligibility amendments where
the exact original live brief cannot safely be replayed.

## Harness and operational surfaces

`benchmark/harness/config.json` pins the selected Codex model, CLI, effort,
exact tools, and isolated reset command. `treatment-surface.json` records tools
and resource templates. The real operational check is:

```
node benchmark/harness/isolated_store_proof.mjs
node benchmark/harness/task_surface_proof.mjs
python3.12 benchmark/harness/freeze_plan.py --check
```

The reset proof publishes and reads this repo's real committed `AGENTS.md`
through HTTP and MCP, observes dirty D1, replaces that same per-run store,
and checks emptiness plus disappearance of the resource. The receipt is
`issue-58-cold-reset.json`. Its actual schemas are archived, not estimated.
This demonstrates local Cloudflare workerd with actual Wrangler D1, KV, R2,
and Durable Object stores on the personal host. It is not a remote Cloudflare
production-reset demonstration. #33 must explicitly register the treatment
topology and its limits; local workerd timing cannot silently establish the
effect of hosted production latency.

The task surface command verifies the recovered manifest's committed corpus
hash, imports those exact committed bytes into a separate isolated Worker,
and reads the resulting resource listing. Its receipt is
`issue-58-task-surface.json`. It launches no agent and requires no freeze tag.

The first independent rerun collided with a concurrent check using the same
proof namespace. It returned HTTP 503 and is preserved in
`issue-58-cold-reset-failed-attempt.log`. The final check runs serially. This
failed operational check is not benchmark data and has not been relabeled as
a successful observation.

Production read-only checks used `curl --fail --silent --show-error --max-time
30 https://mcp.ariaxhan.com/health` and `/version`. Both returned HTTP 200;
`issue-58-production.json` records deployed commit
`2bb9d3c7e9dad577e500ea6fcecce146d545adf4`. Python urllib's initial default request
received 403; curl was the working transport. No production records were reset.

The mapping retains every existing archive identity, marks inactive pre-freeze
repeat assignments, and adds replacement repeat identities. Ten repeated tasks
are seeded from the first 30 confirmatory ranks. Tests check every permitted
N from 30 to 50 gives `20 + 2*N + 40` active runs. The archive's conservative
raw reconciliation still lists never-run rows, including inactive assignments;
their explicit mapping dispositions must accompany the later archive audit.
No row is silently deleted or represented as captured data.

## Statistical inputs and validation

`power-methods.md` defines the fixed simulation seed, normal planning
assumption, pilot-SD upper confidence limit, heavy-tail and skew sensitivities,
distinct improvement and joint-success powers, correctness scenarios, and cap
behavior. `stats.py` globally maximizes the exact paired tail with Bernstein
bounds and inverts that test. P-value tolerance is 1e-8, coordinate tolerance
is 1e-6, and interval endpoints are conservative. The report requires the
Holm-compatible lower bound strictly above the margin.

`numerical-validation.json` hashes the numerical code, methods, tests and
synthetic receipts. The primary smoke executes the actual 10,000-resample BCa
rule with reduced synthetic trials. The receipts explicitly say validation
only. Full production power simulations and actual pilot variance have not
been obtained, and no confirmatory effect informed the rule. A separate review
of the numerical implementation found no substantive issue; additional small
finite-law coverage checks stayed within the nominal error level. That review
does not certify future benchmark outcomes.

Checks run during this attempt:

```
npm ci
npm test
npm run typecheck
python3.12 -m unittest tests/bench_power_test.py tests/bench_harness_test.py tests/bench_freeze_inputs_test.py tests/bench_correctness_report_test.py benchmark/tasks/test_preflight.py
python3 tests/archive.py
```

The repo test command passed 195 Node tests, forward migrations, and seven
archive tests, as recorded by its terminal output. Typecheck passed. The
The 27 Python checks passed. They validate numerical boundaries, seeded identity mapping, strict
correctness reporting, manifest integrity, and synthetic harness regression.
The initial repo test command lacked installed `tsx` and `tsc`; `npm ci` fixed
that before the passing runs.

Local-model shadow comparison was ineligible: before edits there was no
existing failing isolated acceptance test for the new simulation, inversion,
or source recovery. The reset acceptance also requires a real HTTP Worker and
Wrangler stores. No shadow output was applied or graded.

Scope throughout: personal-project corpus only. No excluded data, repos,
issues, or MCP content were read, ingested, quoted, or served.


## Amendment C reconciliation (final)

Frame: `benchmark/tasks/pool-v2-amended.json` (seed 20261215, 10 pilot + 50 confirmatory). `readiness.py` now audits that frame: `60` of `60` tasks ready, missing `[]`, `bench_prereg_v1_exists` = `False`. Source head at receipt: `e2d96d8332c92d7514796fe8957bb59d5824ef9f`.

Run IDs: one immutable mapping. Archive R001-R200 belong to the superseded v1 pool; they are retired (never run), keep their journal entries, and are never recycled (`run-dispositions.json`, `run-id-mapping.json`). The active schedule is R201-R360 (pilot 20, confirmatory 100, repeatability 40), appended to `ledger.md` by `extend_ledger.py` and to the archive journal by `scripts/archive/seed_ledger.py` (journal now 360 rows, first 200 byte for byte unchanged). Arm order, repeat selection (`20261215|repeat-floor30`, ten tasks from confirmatory ranks 1-30) and block shuffles are seeded; `freeze_plan.py --check` reproduces plan and mapping. Plan sha256 `32d603d77ab7e12a259c7fb5ecd4d5decf28634147eb61f9502b2e8fa6cf07e7`.

Commands run this attempt: `python3.12 benchmark/tasks/preflight_recovered.py /Users/slowember/VaultsInternal/CodingVault` (ready, 60 of 60 qualified), `python3.12 benchmark/harness/freeze_plan.py --check`, `node benchmark/harness/isolated_store_proof.mjs`, `node benchmark/harness/task_surface_proof.mjs`, `python3.12 tests/bench_*_test.py`, `benchmark/tasks/test_*.py`. All passed. No agent arm, pilot or freeze ran; #33 owns bench-prereg-v1.
