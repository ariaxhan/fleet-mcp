#!/usr/bin/env python3
"""Oracle for kernel-claude#29: detect-secrets.sh must block Anthropic, GCP and Azure credentials (runs the hook offline)."""
import json, subprocess, sys
from pathlib import Path

HOOK = Path('hooks/scripts/detect-secrets.sh')
fails = []
if not HOOK.is_file():
    print('missing hooks/scripts/detect-secrets.sh'); sys.exit(1)

def run(content):
    payload = json.dumps({'tool_input': {'content': content}})
    r = subprocess.run(['bash', str(HOOK)], input=payload, capture_output=True, text=True, timeout=20)
    return r.returncode

def blocked(content): return run(content) == 2

# samples are assembled at runtime so no literal credential-shaped string sits in this file
a = 'sk' + '-' + 'ant' + '-' + 'A1b2C3d4E5f6G7h8I9j0K1l2M3n4'
gcp_sa = '{\n  "type": ' + '"service' + '_account",\n  "project_id": "demo-project",\n  "private_key_id": "0123456789abcdef"\n}'
gcp_sa_tight = '{"type":"service' + '_account","project_id":"p"}'
gcp_key = 'AI' + 'za' + 'SyA1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6q7r8'[:35]
key88 = ('Zm9vYmFyYmF6' * 8)[:86] + '=='
az = 'DefaultEndpoints' + 'Protocol=https;AccountName=demostore;AccountKey=' + key88 + ';EndpointSuffix=core.windows.net'
az_min = 'DefaultEndpoints' + 'Protocol=https;AccountName=demostore;'

if not blocked(a): fails.append('Anthropic API key (sk-ant-...) is not blocked')
if not blocked('ANTHROPIC_API_KEY=' + a): fails.append('Anthropic key in an assignment is not blocked')
if not (blocked(gcp_sa) or blocked(gcp_sa_tight) or blocked(gcp_key)):
    fails.append('no Google Cloud credential form (service account JSON key or API key) is blocked')
if not (blocked(az) or blocked(az_min)): fails.append('Azure storage connection string is not blocked')
# existing behavior preserved and benign content allowed
aws = 'AK' + 'IA' + 'ABCDEFGHIJKLMNOP'
if not blocked(aws): fails.append('existing AWS key detection regressed')
if not blocked('-----BEGIN RSA ' + 'PRIVATE KEY-----'): fails.append('existing private key detection regressed')
for ok_text in ['const answer = 42;\n// plain code', 'export default {"type": "module", "name": "x"}', 'sk-ant is a prefix mentioned in docs', 'hello world']:
    if run(ok_text) != 0: fails.append(f'false positive on benign content: {ok_text[:30]!r}')
if run('') != 0: fails.append('empty content must exit 0')
if fails: print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
