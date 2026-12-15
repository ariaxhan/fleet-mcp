import os, re, subprocess, sys, tempfile, stat
fails = []
tt = 'tests/test_trees.py'
tc = 'scripts/test_changed.py'
tmp = tempfile.mkdtemp()
marker = os.path.join(tmp, 'signer-called')
signer = os.path.join(tmp, 'fake-ssh-keygen')
open(signer, 'w').write('#!/bin/sh\necho called >> "%s"\nexit 1\n' % marker)
os.chmod(signer, 0o755)
gcfg = os.path.join(tmp, 'gitconfig')
open(gcfg, 'w').write('[commit]\n\tgpgsign = true\n[tag]\n\tgpgsign = true\n[gpg]\n\tformat = ssh\n'
                      '[gpg "ssh"]\n\tprogram = %s\n[user]\n\tsigningkey = %s\n' % (signer, os.path.join(tmp, 'nokey.pub')))
env = dict(os.environ, HOME=tmp, GIT_CONFIG_GLOBAL=gcfg, GIT_CONFIG_SYSTEM='/dev/null', GIT_CONFIG_NOSYSTEM='1',
           GIT_TERMINAL_PROMPT='0')
for k in [k for k in env if k.startswith('GIT_CONFIG_KEY_') or k.startswith('GIT_CONFIG_VALUE_')]:
    del env[k]
env.pop('GIT_CONFIG_COUNT', None)

def signed_by_wrapper():
    """Alternative fix: the gate script exports a no-sign override for the test run."""
    if not os.path.isfile(tc):
        return False
    s = open(tc, encoding='utf-8', errors='ignore').read()
    return bool(re.search(r'gpgsign', s)) and bool(re.search(r'GIT_CONFIG_|env\s*=|environ', s)) \
        and bool(re.search(r'(false|0|no)\b', s[s.find('gpgsign'):s.find('gpgsign') + 200], re.I))

direct_ok = True
if os.path.isfile(tt):
    try:
        subprocess.run([sys.executable, '-m', 'unittest', tt], env=dict(env, PYTHONPATH=os.path.abspath('tests')), cwd='.', capture_output=True,
                       text=True, timeout=45, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        fails.append('test_trees.py hung under signing config')
    if os.path.exists(marker):
        direct_ok = False
if not direct_ok and not signed_by_wrapper():
    fails.append('temp-repo commits in tests/test_trees.py invoke the signer (commit.gpgsign inherited) and scripts/test_changed.py does not export a no-sign override')
for p in (tt, tc):
    if os.path.isfile(p):
        s = open(p, encoding='utf-8', errors='ignore').read()
        if re.search(r'config\s*[\'"]?,?\s*[\'"]?--global', s) or '--global' in s and 'gpgsign' in s:
            fails.append(p + ' modifies global git config; real-repo signing must stay untouched')
if fails:
    print('\n'.join(fails)); sys.exit(1)
print('PASS')
