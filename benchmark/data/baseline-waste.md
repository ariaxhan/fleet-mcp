# Personal-project baseline waste on the task pool (fleet-mcp#28)

Source: `benchmark/data/baseline-waste.json`, produced by `benchmark/pool/baseline.py` from `benchmark/tasks/pool.json` and the runner attempt logs. Measured before preregistration. Counts measure repetition, not proven avoidability.

Attempt log availability (all pool attempts): {'missing': 148, 'claude-result-only': 17, 'codex': 10, 'unparsed': 7}

| Slice | Tasks | Tasks with Codex trace | Extra file re-reads / reads | Extra repeat commands / commands | Sleep commands / commands | Poll commands / commands | Tasks with recall | Tasks with sleep | Multi-attempt tasks | Non-done / all attempts |
|---|---|---|---|---|---|---|---|---|---|---|
| overall | 60 | 6 | 282/481 = 58.6% | 12/448 = 2.7% | 0/448 = 0.0% | 7/448 = 1.6% | 6/6 | 0/6 | 25/60 = 41.7% | 118/182 = 64.8% |
| role pilot | 10 | 0 | 0/0 (undefined, denominator 0) | 0/0 (undefined, denominator 0) | 0/0 (undefined, denominator 0) | 0/0 (undefined, denominator 0) | 0/0 | 0/0 | 4/10 = 40.0% | 13/24 = 54.2% |
| role confirmatory | 50 | 6 | 282/481 = 58.6% | 12/448 = 2.7% | 0/448 = 0.0% | 7/448 = 1.6% | 6/6 | 0/6 | 21/50 = 42.0% | 105/158 = 66.5% |
| class continuity | 17 | 1 | 26/75 = 34.7% | 8/75 = 10.7% | 0/75 = 0.0% | 2/75 = 2.7% | 1/1 | 0/1 | 17/17 = 100.0% | 112/131 = 85.5% |
| class polling | 14 | 2 | 27/54 = 50.0% | 0/54 = 0.0% | 0/54 = 0.0% | 2/54 = 3.7% | 2/2 | 0/2 | 4/14 = 28.6% | 3/18 = 16.7% |
| class reference | 8 | 1 | 136/184 = 73.9% | 0/119 = 0.0% | 0/119 = 0.0% | 1/119 = 0.8% | 1/1 | 0/1 | 3/8 = 37.5% | 2/11 = 18.2% |
| class reexecution | 21 | 2 | 93/168 = 55.4% | 4/200 = 2.0% | 0/200 = 0.0% | 2/200 = 1.0% | 2/2 | 0/2 | 1/21 = 4.8% | 1/22 = 4.5% |

## Limits

- Only Codex attempt logs carry a command trace; Claude logs are result-only and are NOT MEASURABLE for repeat reads, polling, sleeps and recall.
- Many attempt log directories were offloaded or deleted; those attempts are counted as missing, not imputed.
- Counts measure repetition, not necessity: avoidability is bounded, not proven (PRD Section 1.2).
- Read detection matches cat/sed -n/head/tail/nl/bat of a path; reads by other tools are not counted (lower bound).
- Attempts per task and non-done attempts come from the runner ledger and cover every pool task.
