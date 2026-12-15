#!/usr/bin/env python3
"""Oracle for nexus-office#2137: runner tests must reconcile with the installed SDK ten-minute stall policy.

Checks (offline, stdlib only, no agents launched):
  - runtime policy was not loosened (installed SDK STALL_S == 600; no stall_s override raising it in runner/)
  - the owned-wait test modules pass against the real installed SDK
  - the tests have teeth: against temporary mutated copies of the SDK loop module they must FAIL when
    the default is raised to 20 minutes, when the boundary is off by one, and when CPU progress by
    owned descendants stops counting as activity.
"""
import os, re, shutil, subprocess, sys, tempfile

MODS = ['runner.tests.test_waiting', 'runner.tests.test_descendant_activity', 'runner.tests.test_liveness']
fails = []
exe = shutil.which('python3.12') or sys.executable


def run(extra_path=None):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    if extra_path:
        env['PYTHONPATH'] = extra_path + os.pathsep + env.get('PYTHONPATH', '')
    try:
        r = subprocess.run([exe, '-m', 'unittest'] + MODS, capture_output=True, text=True, timeout=50, env=env)
    except subprocess.TimeoutExpired:
        return 124, 'timeout'
    return r.returncode, r.stdout + r.stderr


probe = subprocess.run([exe, '-c', 'import runner_sdk.loop as l,sys;print(l.__file__);print(l.STALL_S)'],
                       capture_output=True, text=True)
if probe.returncode != 0:
    print('FAIL: runner_sdk not importable: ' + probe.stderr[-300:]); sys.exit(1)
loop_file, stall = probe.stdout.split()
if float(stall) != 600:
    print('FAIL: installed SDK stall policy is not ten minutes'); sys.exit(1)

# runtime must not have been loosened inside the repo
for root, _, files in os.walk('runner'):
    if os.sep + 'tests' in root + os.sep or '__pycache__' in root: continue
    for f in files:
        if f.endswith('.py'):
            t = open(os.path.join(root, f), encoding='utf-8', errors='replace').read()
            for m in re.finditer(r"stall_s['\"]?\s*[:=,]\s*(\d+)", t):
                if int(m.group(1)) > 600:
                    fails.append('runtime stall_s raised above ten minutes in %s/%s' % (root, f))

rc, out = run()
if rc != 0:
    fails.append('owned-wait test modules fail against the installed SDK:\n' + out[-700:])
else:
    src = open(loop_file, encoding='utf-8').read()
    MUT = {
        'default raised to twenty minutes': (r"^STALL_S = 10 \* 60", "STALL_S = 20 * 60"),
        'boundary off by one': (r"return now - mark\[2\] >= float\(self\.cfg\.get\('stall_s', STALL_S\)\)",
                                "return now - mark[2] > float(self.cfg.get('stall_s', STALL_S))"),
        'cpu progress ignored': (r"abs\(cpu - mark\[1\]\) >= STALL_CPU_S", "False"),
    }
    sdk_dir = os.path.dirname(loop_file)
    for name, (pat, rep) in MUT.items():
        new, n = re.subn(pat, lambda _m: rep, src, count=1, flags=re.M)
        if n != 1:
            print('INTERNAL: mutation not applicable: ' + name); sys.exit(2)
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(sdk_dir, os.path.join(d, 'runner_sdk'), ignore=shutil.ignore_patterns('__pycache__'))
            with open(os.path.join(d, 'runner_sdk', 'loop.py'), 'w', encoding='utf-8') as f: f.write(new)
            mrc, _ = run(d)
        if mrc == 0:
            fails.append('tests do not detect policy mutation: ' + name)

if fails:
    print('FAILURES:')
    for f in fails: print(' - ' + f)
    sys.exit(1)
print('PASS')
