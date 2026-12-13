#!/usr/bin/env python3
"""R2 Issue Context: route gh issue view/list calls through issue_get / issue_list."""
import re, replay_lib as L

ins, scope = L.scoped_sessions()
calls = uniq = repeats = changed = 0
b_all = b_repeat = b_unique = 0
writes = 0
sess = set()
for kind, p in ins:
    first = {}
    for c in L.session_calls(kind, p)[0]:
        if re.search(r"\bgh\s+issue\s+(close|comment|edit|create|reopen)\b", c["cmd"]):
            writes += 1
        if not L.is_gh_issue(c["cmd"]):
            continue
        calls += 1; sess.add(c["sid"])
        key = re.sub(r"\s+", " ", c["cmd"]).strip()
        b_all += c["out_bytes"]
        if key not in first:
            first[key] = c["out_sha"]; uniq += 1; b_unique += c["out_bytes"]
        elif first[key] != c["out_sha"]:
            changed += 1; first[key] = c["out_sha"]  # content changed between fetches: necessary, not waste
        else:
            repeats += 1; b_repeat += c["out_bytes"]
sch = L.schema_overhead()
res = dict(replay="R2", area="Issue Context", scope=scope, gh_issue_read_calls=calls, unique_per_session=uniq,
    avoidable_repeat_fetches=repeats, changed_content_refetches_counted_necessary=changed,
    output_bytes_all=b_all, output_bytes_avoidable_repeats=b_repeat, output_bytes_unique=b_unique,
    with_calls=uniq + changed, with_output_bytes_conservative=b_unique,
    issue_write_calls_not_routed=writes, sessions_using=len(sess),
    schema_tokens_added_with_side=sch["schema_delta_input_tokens"] * len(sess),
    target_bar="one fetch per unique issue per session (target, not measured)",
    changed_file_check="output-hash comparison per (session, command): a repeat with different output is counted necessary")
L.save("R2", res)
