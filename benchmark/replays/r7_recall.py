#!/usr/bin/env python3
"""R7 Recall: agentdb recall/learn via bash vs recall_query; adoption counts."""
import re, replay_lib as L

ins, scope = L.scoped_sessions()
rec = learn = other = out_b = 0; sess_n = len(ins); sess_recall = set(); sess_any = set()
for kind, p in ins:
    for c in L.session_calls(kind, p)[0]:
        if c["name"] in ("Read", "Grep", "Glob", "Edit", "Write") or "agentdb" not in c["cmd"]:
            continue
        sess_any.add(c["sid"]); out_b += c["out_bytes"]
        if re.search(r"agentdb\s+recall", c["cmd"]):
            rec += 1; sess_recall.add(c["sid"])
        elif re.search(r"agentdb\s+learn", c["cmd"]):
            learn += 1
        else:
            other += 1
sch = L.schema_overhead()
res = dict(replay="R7", area="Recall", scope=scope, sessions_in_scope=sess_n, agentdb_recall_calls=rec,
    agentdb_learn_calls=learn, agentdb_other_calls=other, bash_output_bytes=out_b,
    sessions_with_recall=len(sess_recall), recall_adoption_pct=L.pct(len(sess_recall), sess_n),
    with_side_recall_query_calls=rec, with_side_schema_tokens=sch["schema_delta_input_tokens"] * len(sess_any),
    schema_bytes_recall_tools={k: v for k, v in sch["schema_bytes_by_tool"].items() if k.startswith("recall")},
    latency="dropped from replays (counts only); MCP vs bash latency is measured elsewhere and any figure there is not a replay result",
    store_health="stale-schema DB counts are not recomputed here: they come from the baseline report and are not in-scope-verified by this replay",
    target_bar="recall from any MCP client; adoption measurable (target, not measured)",
    changed_file_check="n/a: recall queries")
L.save("R7", res)
