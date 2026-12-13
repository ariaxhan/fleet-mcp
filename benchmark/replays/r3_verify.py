#!/usr/bin/env python3
"""R3 Verify: run each check once per unchanged content; count invocations and browser launches."""
import re, replay_lib as L

CHECK = re.compile(r"\bnpm\s+(run\s+)?(verify\S*|test\S*|typecheck|build)\b|\bpytest\b|\btsx\s+--test\b|\btsc\b|\bnode\s+--test\b|\bnode\s+scripts/\S*(sweep|verify)\S*|\bwrangler\s+deploy\b.*--dry-run|\bplaywright\b|\bpuppeteer\b|\bchromium\b")
LAUNCH = re.compile(r"\bplaywright\b|\bpuppeteer\b|\bchromium\b")
ins, scope = L.scoped_sessions()
inv = unique = nec = launches = launches_nec = 0
sess = set()
by_check = {}
for kind, p in ins:
    last_write, seen = 0, {}
    for c in L.session_calls(kind, p)[0]:
        if c["wrote"]:
            last_write = c["i"]
        if c["name"] in ("Read", "Grep", "Glob") or not CHECK.search(c["cmd"]):
            continue
        key = re.sub(r"\s+", " ", c["cmd"]).strip()[:200]
        inv += 1; sess.add(c["sid"]); by_check[key] = by_check.get(key, 0) + 1
        l = bool(LAUNCH.search(c["cmd"])); launches += l
        # hashes are not in transcripts: proxy = a write/commit call occurred since the previous run of the same check
        if key not in seen or seen[key] < last_write:
            unique += 1; launches_nec += l
        seen[key] = c["i"]
sch = L.schema_overhead()
res = dict(replay="R3", area="Verify", scope=scope, check_invocations=inv, necessary_invocations_with_side=unique,
    avoidable_invocations=inv - unique, browser_launches=launches, necessary_browser_launches=launches_nec,
    sessions_using=len(sess), top_repeated_checks=sorted(((L.sha(k)[:12], v) for k, v in by_check.items()), key=lambda x: -x[1])[:10],
    schema_tokens_added_with_side=sch["schema_delta_input_tokens"] * len(sess),
    target_bar="one run per unique file hash; launches only for changed content (target, not measured)",
    changed_file_check="PROXY: file hashes are absent from transcripts; a repeat is necessary if any write/commit call occurred since the previous identical check in the session. Hash-exact check is UNPROVEN until the server's content hashes exist (G2)")
L.save("R3", res)
