#!/usr/bin/env python3
"""R6 Brief: duplicate task pairs and pointer prompts; retry reads the brief once."""
import re, replay_lib as L

ins, scope = L.scoped_sessions()
firsts = {}; pairs = 0; pair_bytes = 0; pointer = 0; refetch_calls = 0; refetch_bytes = 0; n = 0; sess = set()
for kind, p in ins:
    calls, users = L.session_calls(kind, p)
    if not users:
        continue
    n += 1
    u = users[0]
    if len(u.encode()) < 600 and re.search(r"#\d+|issue", u, re.I):
        pointer += 1
    h = L.sha(u.strip())
    if h in firsts:
        pairs += 1; pair_bytes += len(u.encode())
        early = [c for c in calls[:20] if L.is_gh_issue(c["cmd"])]
        refetch_calls += len(early); refetch_bytes += sum(c["out_bytes"] for c in early)
        sess.add(calls[0]["sid"] if calls else h[:12])
    firsts[h] = 1
sch = L.schema_overhead()
res = dict(replay="R6", area="Brief", scope=scope, sessions_with_prompt=n, pointer_prompts=pointer,
    duplicate_task_pairs=pairs, duplicate_prompt_bytes=pair_bytes,
    retry_issue_refetch_calls=refetch_calls, retry_issue_refetch_bytes=refetch_bytes,
    with_side_brief_reads=pairs, sessions_using=len(sess),
    schema_tokens_added_with_side=sch["schema_delta_input_tokens"] * len(sess),
    brief_tool_schema="no brief tool in the spike schema set: its schema overhead is UNPROVEN until built (G2)",
    prior_error_not_repeated="not measurable from counts alone: UNPROVEN, needs the agent experiment",
    target_bar="retry does not repeat the first attempt's error (target, not measured)",
    changed_file_check="n/a: duplicates are identified by prompt content hash")
L.save("R6", res)
