# Personal-project baseline waste on the task pool (fleet-mcp#28)

Source: `benchmark/data/baseline-waste.json`, produced by `benchmark/pool/baseline.py` from `benchmark/tasks/pool.json` and the runner attempt logs. Measured before preregistration. Counts measure repetition, not proven avoidability.

Attempt log availability (all pool attempts): {'missing': 161, 'codex': 11, 'claude-result-only': 19, 'unparsed': 7}

| Slice | Tasks | Tasks with Codex trace | Extra file re-reads / reads | Extra repeat commands / commands | Sleep commands / commands | Poll commands / commands | Tasks with recall | Tasks with sleep | Multi-attempt tasks | Non-done / all attempts |
|---|---|---|---|---|---|---|---|---|---|---|
| overall | 60 | 7 | 282/488 = 57.8% | 12/460 = 2.6% | 0/460 = 0.0% | 10/460 = 2.2% | 7/7 | 0/7 | 25/60 = 41.7% | 135/198 = 68.2% |
| role pilot | 10 | 1 | 10/25 = 40.0% | 0/27 = 0.0% | 0/27 = 0.0% | 2/27 = 7.4% | 1/1 | 0/1 | 4/10 = 40.0% | 11/22 = 50.0% |
| role confirmatory | 50 | 6 | 272/463 = 58.7% | 12/433 = 2.8% | 0/433 = 0.0% | 8/433 = 1.8% | 6/6 | 0/6 | 21/50 = 42.0% | 124/176 = 70.5% |
| class continuity | 18 | 2 | 26/82 = 31.7% | 8/87 = 9.2% | 0/87 = 0.0% | 5/87 = 5.7% | 2/2 | 0/2 | 18/18 = 100.0% | 129/149 = 86.6% |
| class polling | 15 | 2 | 27/54 = 50.0% | 0/54 = 0.0% | 0/54 = 0.0% | 2/54 = 3.7% | 2/2 | 0/2 | 4/15 = 26.7% | 3/19 = 15.8% |
| class reference | 6 | 1 | 136/184 = 73.9% | 0/119 = 0.0% | 0/119 = 0.0% | 1/119 = 0.8% | 1/1 | 0/1 | 2/6 = 33.3% | 2/8 = 25.0% |
| class reexecution | 21 | 2 | 93/168 = 55.4% | 4/200 = 2.0% | 0/200 = 0.0% | 2/200 = 1.0% | 2/2 | 0/2 | 1/21 = 4.8% | 1/22 = 4.5% |

## Limits

- Only Codex attempt logs carry a command trace; Claude logs are result-only and are NOT MEASURABLE for repeat reads, polling, sleeps and recall.
- Many attempt log directories were offloaded or deleted; those attempts are counted as missing, not imputed.
- Counts measure repetition, not necessity: avoidability is bounded, not proven (PRD Section 1.2).
- Read detection matches cat/sed -n/head/tail/nl/bat of a path; reads by other tools are not counted (lower bound).
- Attempts per task and non-done attempts come from the runner ledger and cover every pool task.
