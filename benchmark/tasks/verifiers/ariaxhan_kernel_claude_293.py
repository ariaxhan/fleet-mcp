#!/usr/bin/env python3
"""Oracle for kernel-claude#293: comment/review triggers of claude.yml must require a trusted author.

Extracts the claude job's `if:` expression and evaluates it with a small GitHub-expression
interpreter against synthetic event payloads. Offline, stdlib only.
"""
import json, re, sys

PATH = '.github/workflows/claude.yml'
fails = []


def fail(m):
    fails.append(m)


TOK = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|'((?:[^']|'')*)'|(&&|\|\||==|!=|<=|>=|<|>|!|\(|\)|\[|\]|,|\.\*|\.)|([A-Za-z_][A-Za-z0-9_-]*))")


def tokenize(s):
    pos, out = 0, []
    s = s.strip()
    while pos < len(s):
        m = TOK.match(s, pos)
        if not m:
            raise ValueError('bad token at: ' + s[pos:pos + 20])
        pos = m.end()
        if m.group(1) is not None: out.append(('num', float(m.group(1))))
        elif m.group(2) is not None: out.append(('str', m.group(2).replace("''", "'")))
        elif m.group(3) is not None: out.append(('op', m.group(3)))
        else: out.append(('id', m.group(4)))
        while pos < len(s) and s[pos].isspace(): pos += 1
    return out


def truthy(v):
    return not (v is None or v is False or v == 0 or v == '')


def eq(a, b):
    if isinstance(a, str) and isinstance(b, str): return a.lower() == b.lower()
    return a == b


def contains(a, b):
    if isinstance(a, str):
        return b is not None and str(b).lower() in a.lower()
    if isinstance(a, list):
        return any(eq(x, b) for x in a)
    return False


class P:
    def __init__(self, toks, ctx):
        self.t, self.i, self.ctx = toks, 0, ctx

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self, v=None):
        k = self.peek()
        if v is not None and k[1] != v: raise ValueError('expected %s got %s' % (v, k))
        self.i += 1
        return k

    def parse(self):
        v = self.or_()
        if self.i != len(self.t): raise ValueError('trailing tokens')
        return v

    def or_(self):
        v = self.and_()
        while self.peek() == ('op', '||'):
            self.take(); r = self.and_(); v = v if truthy(v) else r
        return v

    def and_(self):
        v = self.cmp()
        while self.peek() == ('op', '&&'):
            self.take(); r = self.cmp(); v = r if truthy(v) else v
        return v

    def cmp(self):
        v = self.un()
        while self.peek()[0] == 'op' and self.peek()[1] in ('==', '!=', '<', '>', '<=', '>='):
            op = self.take()[1]; r = self.un()
            if op == '==': v = eq(v, r)
            elif op == '!=': v = not eq(v, r)
            else: v = {'<': v < r, '>': v > r, '<=': v <= r, '>=': v >= r}[op]
        return v

    def un(self):
        if self.peek() == ('op', '!'):
            self.take(); return not truthy(self.un())
        return self.post()

    def post(self):
        v = self.prim()
        while True:
            k = self.peek()
            if k == ('op', '.'):
                self.take(); name = self.take()[1]
                v = v.get(name) if isinstance(v, dict) else None
            elif k == ('op', '.*'):
                self.take(); self.take('.'); name = self.take()[1]
                src = v if isinstance(v, list) else (list(v.values()) if isinstance(v, dict) else [])
                v = [x.get(name) for x in src if isinstance(x, dict)]
            elif k == ('op', '['):
                self.take(); idx = self.or_(); self.take(']')
                if isinstance(v, dict): v = v.get(idx)
                elif isinstance(v, list) and isinstance(idx, float) and 0 <= int(idx) < len(v): v = v[int(idx)]
                else: v = None
            else:
                return v

    def prim(self):
        k, v = self.take()
        if k in ('num', 'str'): return v
        if k == 'op' and v == '(':
            r = self.or_(); self.take(')'); return r
        if k == 'id':
            if v in ('true', 'false', 'null'): return {'true': True, 'false': False, 'null': None}[v]
            if self.peek() == ('op', '('):
                self.take(); args = []
                if self.peek() != ('op', ')'):
                    args.append(self.or_())
                    while self.peek() == ('op', ','):
                        self.take(); args.append(self.or_())
                self.take(')')
                return self.call(v, args)
            return self.ctx.get(v)
        raise ValueError('unexpected token %r' % ((k, v),))

    def call(self, name, a):
        n = name.lower()
        if n == 'contains': return contains(a[0], a[1])
        if n == 'startswith': return str(a[0]).lower().startswith(str(a[1]).lower())
        if n == 'endswith': return str(a[0]).lower().endswith(str(a[1]).lower())
        if n == 'fromjson': return json.loads(a[0])
        if n == 'tojson': return json.dumps(a[0])
        if n == 'format':
            s = a[0]
            for j, x in enumerate(a[1:]): s = s.replace('{%d}' % j, str(x))
            return s
        if n == 'join': return (a[1] if len(a) > 1 else ',').join(map(str, a[0]))
        raise ValueError('unsupported function ' + name)


def evaluate(expr, ctx):
    e = expr.strip()
    m = re.fullmatch(r'\$\{\{(.*)\}\}', e, re.S)
    if m: e = m.group(1)
    return truthy(P(tokenize(e), ctx).parse())


try:
    lines = open(PATH, encoding='utf-8').read().split('\n')
except OSError as ex:
    print('FAIL: cannot read ' + PATH + ': ' + str(ex)); sys.exit(1)

jstart = next((i for i, l in enumerate(lines) if re.match(r'^jobs:\s*$', l)), None)
if jstart is None:
    print('FAIL: no jobs: section'); sys.exit(1)
cond, ifidx = None, None
for i in range(jstart + 1, len(lines)):
    m = re.match(r'^(\s+)if:\s*(.*)$', lines[i])
    if m and len(m.group(1)) == 4:  # job-level key: jobs > name > if
        ifidx = i; ind = len(m.group(1)); rest = m.group(2).strip()
        if re.fullmatch(r'[|>][+-]?', rest):
            parts = []
            for l in lines[i + 1:]:
                if l.strip() == '': continue
                if len(l) - len(l.lstrip()) <= ind: break
                parts.append(l.strip())
            cond = ' '.join(parts)
        else:
            cond = rest
        break
if cond is None:
    print('FAIL: no job-level if: found'); sys.exit(1)

window = lines[max(0, ifidx - 8):ifidx + 12]
cm = [l for l in window if l.strip().startswith('#')]
if not any(re.search(r'untrusted|trusted|collaborator|author|authoriz', l, re.I) for l in cm):
    fail('no comment documenting the author-trust gate near the job if:')

TRUSTED = ['OWNER', 'MEMBER', 'COLLABORATOR']
UNTRUSTED = ['NONE', 'CONTRIBUTOR', 'FIRST_TIME_CONTRIBUTOR', 'FIRST_TIMER', 'MANNEQUIN']


def ctx_for(event, assoc=None, body='please help @claude do this', actor='someone', labels=None):
    ev = {}
    if event in ('issue_comment', 'pull_request_review_comment'):
        ev['comment'] = {'body': body, 'author_association': assoc}
    if event == 'pull_request_review':
        ev['review'] = {'body': body, 'author_association': assoc}
    if event == 'issues':
        ev['issue'] = {'labels': [{'name': n} for n in (labels or [])]}
    return {'github': {'event_name': event, 'actor': actor, 'repository_owner': 'owner', 'event': ev},
            'inputs': {'issue': '5'}}


def check(label, ctx, want):
    try:
        got = evaluate(cond, ctx)
    except Exception as ex:
        fail('%s: expression not evaluable (%s)' % (label, ex)); return
    if got != want:
        fail('%s: expected %s got %s' % (label, want, got))


for ev in ('issue_comment', 'pull_request_review_comment', 'pull_request_review'):
    for a in TRUSTED:
        check('%s trusted %s with @claude' % (ev, a), ctx_for(ev, a), True)
        check('%s trusted %s without @claude' % (ev, a), ctx_for(ev, a, body='hello'), False)
    for a in UNTRUSTED + [None, '']:
        check('%s untrusted %r with @claude' % (ev, a), ctx_for(ev, a), False)
check('dispatch by owner', ctx_for('workflow_dispatch', actor='owner'), True)
check('dispatch by non-owner', ctx_for('workflow_dispatch', actor='mallory'), False)
check('issues labeled claude', ctx_for('issues', labels=['claude']), True)
check('issues without label', ctx_for('issues', labels=['bug']), False)

if fails:
    print('FAILURES:')
    for f in fails: print(' - ' + f)
    sys.exit(1)
print('PASS')
