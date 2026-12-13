#!/usr/bin/env python3
"""R4 Fleet Status: replace poll loops with fleet_wait_for + fleet_what_changed_since."""
import re, replay_lib as L

CLS = [("sqlite3", r"\bsqlite3\b"), ("wait_listen", r"\b(vaults\s+wait|hcom\s+listen|\bwait\b\s+\S+)"),
       ("sleep", r"\bsleep\s+\d"), ("gh", r"\bgh\s+(issue|pr|run|api)\b"), ("ctx_status", r"\b(vaults\s+ctx|nexus\s+status|tbs\s+status|runner\s+status)\b")]
ins, scope = L.scoped_sessions()
counts = {k: 0 for k, _ in CLS}; total = runs = sleeps = 0; sess = set()
for kind, p in ins:
    prev = -10
    for c in L.session_calls(kind, p)[0]:
        if c["name"] in ("Read", "Grep", "Glob", "Edit", "Write"):
            continue
        hit = [k for k, r in CLS if re.search(r, c["cmd"])]
        if not hit:
            continue
        for k in hit:
            counts[k] += 1
        total += 1; sess.add(c["sid"])
        sleeps += "sleep" in hit
        if c["i"] - prev > 3:   # new loop when more than 3 calls since the last poll
            runs += 1
        prev = c["i"]
with_calls = 2 * runs   # one fleet_wait_for + one fleet_what_changed_since per loop
sch = L.schema_overhead()
res = dict(replay="R4", area="Fleet Status", scope=scope, state_check_calls_without=total, by_class=counts,
    poll_loops=runs, state_check_calls_with=with_calls, call_reduction_pct=L.pct(total - with_calls, total),
    sleep_calls_without=sleeps, sleep_calls_with=0, sessions_using=len(sess),
    schema_tokens_added_with_side=sch["schema_delta_input_tokens"] * len(sess),
    dead_credential_launches="not measurable from transcripts: UNPROVEN, needs the agent experiment",
    target_bar="80% fewer state-check calls, no sleep loops (target, not measured)",
    changed_file_check="n/a: state polls, not file reads; a loop boundary is a gap of more than 3 calls")
L.save("R4", res)
