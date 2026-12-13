#!/usr/bin/env python3
"""R1 Exemplar: replace repeated pasted prompt blocks with exemplar fetch references.
Baseline class: repeated pasted bytes in lane prompts (PRD 1.2: 148,020 bytes, 27.3%).
Rebuilt from in-scope personal-project transcripts (the Antigravity prompt set is not in scope-verifiable form)."""
import replay_lib as L

MIN = 200  # bytes: a block shorter than this is not treated as an exemplar paste
ins, scope = L.scoped_sessions()
seen, total, repeat, nrep, nblocks, sess_rep = set(), 0, 0, 0, 0, set()
ref_bytes = 0
for kind, p in ins:
    for e in L.events(kind, p):
        if e["k"] != "user":
            continue
        total += len(e["text"].encode())
        for b in e["text"].split("\n\n"):
            n = len(b.encode())
            if n < MIN:
                continue
            nblocks += 1
            h = L.sha(b.strip())
            if h in seen:
                repeat += n; nrep += 1; sess_rep.add(e["sid"])
                ref_bytes += len(("exemplar_get_doc(name=%s)" % h[:12]).encode())
            seen.add(h)
sch = L.schema_overhead()
sch_tok = sch["schema_delta_input_tokens"] * len(sess_rep)
res = dict(replay="R1", area="Exemplar", scope=scope, unit="bytes", prompt_bytes_total=total, blocks_ge_min=nblocks,
    repeated_blocks=nrep, repeated_bytes_without=repeat, repeated_pct_of_prompt_bytes=L.pct(repeat, total),
    with_reference_bytes=ref_bytes, sessions_with_repeats=len(sess_rep),
    schema_tokens_added_with_side=sch_tok,
    conservative_with_bytes_if_every_ref_fetched=ref_bytes + repeat,
    tokens_per_byte_spike=round(sch["schema_delta_input_tokens"] / sch["schema_bytes_total"], 4),
    net_input_tokens_upper_bound=round((repeat - ref_bytes) * sch["schema_delta_input_tokens"] / sch["schema_bytes_total"]) - sch_tok,
    net_note="net = (repeat bytes minus reference bytes) converted at the spike bytes-per-token ratio, minus schema tokens counted per session; negative means schema overhead exceeds the upper-bound saving",
    target_bar="repeat bytes under 5% of prompt bytes (target, not measured)",
    changed_file_check="n/a: pasted blocks are text; identity is by content hash, a changed block hashes differently and is not counted as repeat")
L.save("R1", res)
