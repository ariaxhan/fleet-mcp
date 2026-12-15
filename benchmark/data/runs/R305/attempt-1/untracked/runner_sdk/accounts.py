"""Which logged-in account runs an agent. Alternate Claude and Codex per attempt; a machine failure flips.

A workspace's repos use only that workspace's accounts (runner/workspace.py); every other repo uses the
personal homes. No secrets here: each account is a config directory the CLI already logged into, and the
agent loads that home's own config (model, hooks, MCP).
"""
import os, re, shutil, subprocess, time
from pathlib import Path

from . import workspace

CODEX = shutil.which('codex') or 'codex'
ENV_POLICY = lambda name, account, env: env
PERSONAL = {
    'personal-codex': {'scope': 'personal', 'cli': 'codex', 'home': Path.home() / '.codex'},
    # default ~/.claude; authenticates with the long-lived `claude setup-token` in the keychain, not the expiring login
    'personal-claude': {'scope': 'personal', 'cli': 'claude', 'home': None},
}


def table():
    t = dict(PERSONAL)
    for w in workspace.load():
        for n, a in getattr(w, 'ACCOUNTS', {}).items():
            t[n] = {**a, 'scope': w.NAME}
    return t


COOL_S = 1800  # an account whose last attempt was a machine failure sits out this long


SCOPE_POLICY = lambda repo, task=None: None
FALLBACK_SCOPE_POLICY = lambda task: None
PRESERVE_SKILLS_SCOPES = ()


def scope(repo, task=None):
    override = SCOPE_POLICY(repo)
    if override is not None:
        return override
    w = workspace.for_repo(repo)
    if w and getattr(w, 'ACCOUNTS', None):
        return w.NAME
    return FALLBACK_SCOPE_POLICY(task) or 'personal'


def available(name, now=None):
    """Retired company accounts cannot become a personal fallback, even by direct invocation."""
    account = table().get(name)
    return bool(account and workspace.active(account['scope'], now))


BROWSER = ('browser', 'chrome', 'signed-in', 'screenshot', 'connector')


def needs_browser(task):
    text = ' '.join(str(task.get(k) or '') for k in ('title', 'note')).lower()
    return any(w in text for w in BROWSER + tuple(workspace.collect('BROWSER')))


def choose(db, scope_name, task=None):
    """The other account from the last one used in this scope, unless that one is cooling after a machine failure.
    Browser work goes to Claude: only Claude agents get Claude in Chrome (Codex has no browser)."""
    from . import usage
    accts = table()
    names = [n for n, a in accts.items() if a['scope'] == scope_name and available(n) and usage.eligible(db, n)]
    if not names:
        return None
    if task is not None and needs_browser(task):
        names = [n for n in names if accts[n]['cli'] == 'claude']
        if not names:
            return None
    last = db.execute('SELECT account FROM attempts WHERE account IN (%s) ORDER BY id DESC LIMIT 1'
                      % ','.join('?' * len(names)), names).fetchone()
    order = names if not last or last[0] != names[0] else names[::-1]
    order.sort(key=lambda n: usage.rank(db, n), reverse=True)
    for n in order:
        r = db.execute('SELECT outcome, ended FROM attempts WHERE account=? AND ended IS NOT NULL ORDER BY id DESC LIMIT 1',
                       (n,)).fetchone()
        managed = db.execute('SELECT 1 FROM account_backoff WHERE account=?', (n,)).fetchone()
        if managed or not r or r[0] != 'machine' or time.time() - r[1] > COOL_S:
            return n
    return None


def keychain_token(service, account='personal'):
    try:
        r = subprocess.run(['security', 'find-generic-password', '-s', service, '-a', account, '-w'],
                           capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def env(name):
    if not available(name):
        raise RuntimeError(f'account {name} is retired; no personal fallback')
    a, e = table()[name], dict(os.environ)
    for k in list(e):  # no inherited identity leaks in; the account's home or its own keychain token is the identity
        if k.startswith(('OPENAI_', 'AZURE_OPENAI_', 'CODEX_', 'ANTHROPIC_API_KEY')) or k in ('CLAUDE_CONFIG_DIR', 'CLAUDE_CODE_OAUTH_TOKEN'):
            e.pop(k)
    if a['cli'] == 'codex':
        e['CODEX_HOME'] = str(a['home'])
    else:
        if a['home']:
            e['CLAUDE_CONFIG_DIR'] = str(a['home'])
        e['CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS'] = '0'  # batch agents wait on slow rewrite subagents; the 10m default ends the attempt with no result JSON (Dec 1 #1942/#1944/#2014/#2015)
        tok = a.get('oauth_token_keychain') and keychain_token(a['oauth_token_keychain'])
        if tok:
            e['CLAUDE_CODE_OAUTH_TOKEN'] = tok
    e['ACCOUNT_SCOPE'] = a['scope']
    return ENV_POLICY(name, a, e)


def argv(name, text, cwd, schema=None, result=None, *, stdin_prompt=False):
    if table()[name]['cli'] == 'codex':
        # Hooks are vetted in-repo (Vaults/.claude/hooks); Codex trust is only grantable interactively (Aria 2026-11-18).
        # Context-forking subagents load their parent's persisted rollout. An
        # ephemeral parent has no rollout and spawn_agent fails before work starts.
        out = [CODEX, 'exec', '--json', '--dangerously-bypass-hook-trust',

               '-s', 'danger-full-access', '-C', str(cwd)]
        if schema:
            out += ['--output-schema', str(schema)]
        if result:
            out += ['-o', str(result)]
        return out + ['-' if stdin_prompt else text]
    # --chrome connects Claude in Chrome (the signed-in browser profile of that home).
    return [shutil.which('claude') or 'claude', '-p', *([] if stdin_prompt else [text]), '--chrome', '--dangerously-skip-permissions']


def preserve_system_skills(name, child_env, workdir, *, custody_root=None):
    """Before our Codex child can refresh its cache, retain its exact managed subtree.

    Local append-only custody, not a backup of CODEX_HOME or a cache restore.
    External clients can still change the cache outside this launch boundary.
    """
    account = table()[name]
    if account['cli'] != 'codex' or account['scope'] not in PRESERVE_SKILLS_SCOPES:
        return
    import hashlib, io, json, stat, tarfile, secrets
    def directory(path, create=False):
        # Do not follow any path component, including a replaced account/store ancestor.
        fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
        try:
            for component in Path(path).absolute().parts[1:]:
                if component in ('.', '..'):
                    raise ValueError('noncanonical custody path')
                if create:
                    try: os.mkdir(component, 0o700, dir_fd=fd)
                    except FileExistsError: pass
                child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                os.close(fd); fd = child
            return fd
        except BaseException:
            os.close(fd); raise
    def owned(st, kind, mask):
        if st.st_uid != os.getuid() or not kind(st.st_mode) or stat.S_IMODE(st.st_mode) & mask:
            raise ValueError('unsafe existing system skills custody ownership/kind/mode')
    root = Path(child_env['CODEX_HOME']) / 'skills' / '.system'
    if not os.path.lexists(root):
        return
    if root.is_symlink() or not root.is_dir():
        raise ValueError('system skills root must be a real directory')
    source_fd = directory(root)
    def capture():
        rows, payload = [], io.BytesIO()
        with tarfile.open(fileobj=payload, mode='w', format=tarfile.PAX_FORMAT) as archive:
            for parent, dirs, files, parent_fd in os.fwalk('.', follow_symlinks=False, dir_fd=source_fd):
                dirs.sort()
                for entry in sorted(dirs + files):
                    st = os.stat(entry, dir_fd=parent_fd, follow_symlinks=False)
                    rel = (Path(parent) / entry).as_posix().removeprefix('./')
                    info = tarfile.TarInfo(rel)
                    info.mode, info.mtime = stat.S_IMODE(st.st_mode), st.st_mtime_ns / 1e9
                    row = {'path': rel, 'mode': info.mode, 'mtime_ns': st.st_mtime_ns}
                    if stat.S_ISLNK(st.st_mode):
                        info.type, info.linkname = tarfile.SYMTYPE, os.readlink(entry, dir_fd=parent_fd)
                        row['link'] = info.linkname
                        archive.addfile(info)
                    elif stat.S_ISDIR(st.st_mode):
                        info.type = tarfile.DIRTYPE
                        row['directory'] = True
                        archive.addfile(info)
                    elif stat.S_ISREG(st.st_mode):
                        fd = os.open(entry, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=parent_fd)
                        with os.fdopen(fd, 'rb') as source:
                            if os.fstat(source.fileno()) != st:
                                raise ValueError('system skills changed while opening')
                            data = source.read()
                        row['sha256'] = hashlib.sha256(data).hexdigest()
                        info.size = len(data)
                        archive.addfile(info, io.BytesIO(data))
                    else:
                        raise ValueError('unsupported system skills entry')
                    rows.append(row)
        return sorted(rows, key=lambda row: row['path']), payload.getvalue()
    try:
        rows, data = capture()
        if capture()[0] != rows:
            raise ValueError('system skills changed during custody capture')
        current_fd = directory(root)
        try:
            before, after = os.fstat(source_fd), os.fstat(current_fd)
            if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
                raise ValueError('system skills root replaced during capture')
        finally:
            os.close(current_fd)
    finally:
        os.close(source_fd)
    store = Path(custody_root or Path.home() / 'Library/Application Support/runner/custody/system-skills')
    if store.resolve() == root.resolve() or root.resolve() in store.resolve().parents:
        raise ValueError('custody must be outside system skills')
    store_fd = directory(store, create=True)
    try:
        owned(os.fstat(store_fd), stat.S_ISDIR, 0o077)
        digest = hashlib.sha256(data).hexdigest()
        name = digest + '.tar'
        dest = store / name
        temporary = '.snapshot-' + secrets.token_hex(16)
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400, dir_fd=store_fd)
        identity = os.fstat(fd)
        try:
            with os.fdopen(fd, 'wb') as saved:
                saved.write(data); saved.flush(); os.fsync(saved.fileno())
            try:
                os.link(temporary, name, src_dir_fd=store_fd, dst_dir_fd=store_fd, follow_symlinks=False)
            except FileExistsError:
                pass
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=store_fd)
            with os.fdopen(fd, 'rb') as archived:
                archived_state = os.fstat(archived.fileno())
                owned(archived_state, stat.S_ISREG, 0o377)
                if hashlib.sha256(archived.read()).hexdigest() != digest:
                    raise ValueError('system skills custody object differs')
            final_state = os.stat(name, dir_fd=store_fd, follow_symlinks=False)
            if (final_state.st_dev, final_state.st_ino) != (archived_state.st_dev, archived_state.st_ino):
                raise ValueError('custody archive replaced during validation')
            current_fd = directory(store)
            try:
                before, after = os.fstat(store_fd), os.fstat(current_fd)
                if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
                    raise ValueError('custody directory replaced during validation')
            finally:
                os.close(current_fd)
            os.fsync(store_fd)
        finally:
            # Never remove a replacement: retain unfamiliar entries for investigation.
            current = os.stat(temporary, dir_fd=store_fd, follow_symlinks=False)
            if (current.st_dev, current.st_ino) == (identity.st_dev, identity.st_ino):
                os.unlink(temporary, dir_fd=store_fd)
    finally:
        os.close(store_fd)
    receipt = Path(workdir) / 'system-skills-custody.json'
    with receipt.open('x') as saved:
        json.dump({'source': str(root), 'object': str(dest), 'sha256': digest, 'entries': rows}, saved, sort_keys=True)
        saved.flush()
        os.fsync(saved.fileno())
