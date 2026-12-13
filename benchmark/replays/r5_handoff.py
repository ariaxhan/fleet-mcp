#!/usr/bin/env python3
"""R5 Handoff: re-done work across compaction/restart; handoff_resume reads prior state once."""
import re, json, replay_lib as L

READ = re.compile(r"^(?:cat|sed\s+-n\s+\S+|head\S*(?:\s+-\S+)*|tail\S*(?:\s+-\S+)*|nl(?:\s+-\S+)*|less|bat)\s+(\S+)")
ins, scope = L.scoped_sessions()
reads = rereads = rereads_changed = comp_total = post_comp_rereads = 0
first_prompts = {}; dup_pairs = 0; dup_bytes = 0; sess = set()
for kind, p in ins:
    calls, users = L.session_calls(kind, p)
    sid = calls[0]["sid"] if calls else L.sha(p)[:12]
    comps = 0
    with open(p, "rb") as f:
        for line in f:
            if b'"compacted"' in line or b"context_compacted" in line:
                comps += 1
    comp_total += comps
    if users:
        h = L.sha(users[0].strip())
        if h in first_prompts:
            dup_pairs += 1; dup_bytes += len(users[0].encode()); sess.add(sid)
        first_prompts[h] = sid
    seen = {}
    for c in calls:
        m = c["name"] == "Read" and c["cmd"] or (READ.match(c["cmd"]).group(1) if READ.match(c["cmd"]) else None)
        if not m:
            continue
        reads += 1
        if m in seen:
            prev_i, prev_sha = seen[m]
            written = any(x["wrote"] and prev_i < x["i"] < c["i"] for x in calls)
            if written or prev_sha != c["out_sha"]:
                rereads_changed += 1   # content changed between reads: necessary
            else:
                rereads += 1; sess.add(sid)
        seen[m] = (c["i"], c["out_sha"])
sch = L.schema_overhead()
res = dict(replay="R5", area="Handoff", scope=scope, file_reads=reads, avoidable_rereads=rereads,
    changed_between_reads_counted_necessary=rereads_changed, compaction_events=comp_total,
    duplicate_first_prompt_pairs=dup_pairs, duplicate_prompt_bytes=dup_bytes,
    with_side_handoff_resume_calls=len(sess), sessions_using=len(sess),
    schema_tokens_added_with_side=sch["schema_delta_input_tokens"] * len(sess),
    worker_death_replay="the kill-and-resume scenario needs the built handoff_resume (G2 open): re-done work with the server is UNPROVEN; this replay counts only the re-done work present in the baseline",
    target_bar="zero re-done work (target, not measured)",
    changed_file_check="output-hash comparison between reads plus a write-between check")
L.save("R5", res)
