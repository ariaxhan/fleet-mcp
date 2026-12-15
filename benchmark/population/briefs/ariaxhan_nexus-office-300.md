Commission: faults as structured machine state — abolish fault text (issues, narratives, human_asks) on the substrate.

Ruling (Aria, 2026-10-15 18:22 PT): "If we see something broken, we fix it. We don't need to talk about it. We don't need to write it down. You don't need to tell me. It just needs to be fixed." Fault reporting changes from prose to structured machine state so the loop is mechanic. Work (builds, features) still runs on work orders like this one; FAULTS never become work orders again.

WHAT EXISTS: nexus/selfrepair.py already emits structured ledger events (repair.opened / attempt_failed / retry_due / stood_down). The text leaks are its escalation paths: escalate_coordinator posts a narrative gh comment to #273, and escalate_human / escalate_mechanism compose prose into human_asks (gate_type new_judgment). The four office watchdogs likewise route confirmed faults to GitHub issues or a FIX-REQUIRED text line.

BUILD:
1. Repair record (the ONLY fault artifact): a machine-state record, JSON, fields exactly: {fault_id, signature, detected_at, source, state, repair: {action, at, by} | null, verification: {surface, result, at} | null, escalation: {act_needed, kind} | null}. States: detected -> repairing -> verified_fixed | escalated. Materialize it ledger-natively (the repair.* events are the log; add a faults view/table or a faults.jsonl the sweep reads mechanically — builder's choice, but it must be queryable as data, never parsed out of prose).
2. One motion: detection -> repair -> verification on the live surface, inside the existing pre-authorized repair envelope, driven from the record's state. A record in detected with no repair transition inside its window is itself advanced by the drain — mechanically, not by a reader.
3. Abolish the text paths for faults: escalate_coordinator's gh-comment and escalate_human/escalate_mechanism's human_ask composition are REMOVED for fault flow. human_asks remains for genuine non-fault judgments (work decisions), untouched.
4. Escalation is a state, not a message: state=escalated only when repair genuinely failed AND a person's hands or a real decision (money / irreversible / identity) is required. The record's escalation.act_needed is ONE plain line naming the act. Main consumes escalated records mechanically; nothing else about a fault is ever surfaced. Silence is the success signal for every other fault.
5. Watchdog re-point (same landing): the four office watchdogs' fault routing emits/consumes repair records instead of creating issues or FIX-REQUIRED lines. Their cron bodies are updated by this commission's lane once the record path is live; until then their existing routing keeps running (no gap).

ACCEPTANCE = demonstration, not description:
- Inject a synthetic fault (dead-path plan in a sandbox ledger or a test signature): its record walks detected -> repairing -> verified_fixed with ZERO issues created, ZERO human_asks rows, ZERO narrative comments — shown from the record store + gh/asks queries.
- Inject a second fault engineered to fail repair and require hands: exactly one record reaches state=escalated with a one-line act_needed; nothing else is emitted anywhere.
- Regression: the existing self-repair suites pass; the Tower gate scenario from 2026-10-15 (mechanism plan quarantined) replays as records only.
