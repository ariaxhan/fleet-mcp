"""Summarize pilot stream-json transcripts: tool calls by name, tokens from the result record, duration."""
import json, sys, glob, os, collections
rows = []
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.jsonl'))):
    calls = collections.Counter(); res = {}; err = 0; answer = ''
    for line in open(f):
        try: e = json.loads(line)
        except Exception: continue
        if e.get('type') == 'assistant':
            for b in e['message'].get('content', []):
                if b.get('type') == 'tool_use': calls[b['name']] += 1
        if e.get('type') == 'user':
            for b in (e['message'].get('content') or []):
                if isinstance(b, dict) and b.get('type') == 'tool_result' and b.get('is_error'): err += 1
        if e.get('type') == 'result': res = e
    u = res.get('usage', {})
    rows.append(dict(run=os.path.basename(f)[:-6], tool_calls=sum(calls.values()), by_tool=dict(calls), tool_errors=err,
        turns=res.get('num_turns'), input=u.get('input_tokens'), output=u.get('output_tokens'),
        cache_read=u.get('cache_read_input_tokens'), cache_create=u.get('cache_creation_input_tokens'),
        cost_usd=res.get('total_cost_usd'), duration_s=round((res.get('duration_ms') or 0)/1000, 1),
        answer_chars=len(res.get('result') or ''), is_error=res.get('is_error')))
print(json.dumps(rows, indent=1))
