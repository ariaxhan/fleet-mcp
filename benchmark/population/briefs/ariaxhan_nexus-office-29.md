🔧 **Ready to build** after the section renderer (M3)

**In one line:** money-swarm already has the ledger, the agents and the approvals queue; the office becomes a window onto that queue, where a Ring 1 escalation is a raised hand and approve or deny goes through the same gate as everything else. No second ledger, no second pipeline.

| | |
|---|---|
| What exists | `Vaults/money-swarm`: `opportunities/current.jsonl`, `prospects/signals.jsonl`, `state/approvals.jsonl`, `state/actions.jsonl`, `state/run-history.jsonl`; seven runnable agents; `automation/policy.py` ring engine (Ring 0 may run, Ring 1 identity-bearing always escalates); `validate.py` fail-closed |
| What the office adds | `client/sources/money_swarm.py`: state (`unconfigured` / `missing` / `stale` / `ok`), the count waiting on Aria first, then the top lanes with `estimate` and `confidence` kept apart from receipts |
| The hand | an approval row in `state/approvals.jsonl` shows like a gate: what, why, the exact draft; answer by id; the answer lands where money-swarm reads it |
| Not this | a `_meta/leads/leads.jsonl` beside money-swarm, or bots that re-find what its agents already find |
| Usable when | one real approval row raises the hand in the app and a deny lands in money-swarm's ledger |

```mermaid
flowchart LR
  MS[(money-swarm<br/>state/approvals.jsonl)] --> SRC[sources/money_swarm.py]
  SRC --> W[world.sections.money_swarm]
  W --> APP[app: waiting on you first]
  APP -- allow / deny by id --> MS
```

**Build**
- [ ] Read money-swarm's README and `automation/approval.py` first; the office writes only what that module already reads
- [ ] `client/sources/money_swarm.py` + `tests/test_money_swarm.py`; freshness from `state/run-history.jsonl`, a red `validate` reported as `stale`, never as an empty board
- [ ] Section card via the renderer issue; a framing
- [ ] Approve or deny: through `/api/decision` with a new kind, same door checks, answered by id

**Check**
- [ ] `validate.py` red → the card says stale with the last good time, rows still shown
- [ ] an approval answered in the app appears in `state/approvals.jsonl` with the id, and nowhere else

Why not the gig desk as drafted: it is real code (`wip/gig-desk`: `sources/leads.py`, 21 tests, `docs/gig-desk.md`) with three good rules worth keeping (a claim is never folded into a receipt; draft, never send; the voice file comes first), but it stands up a second ledger and three bots beside a system that already does the finding. Held 2026-08-26.
