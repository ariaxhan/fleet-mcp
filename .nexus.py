"""Runner workspace for ariaxhan/fleet-mcp (interface: nexus-office runner/workspace.py)."""
import hashlib
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = 'fleet'
TITLE = 'Fleet MCP'
REPOS = ('ariaxhan/fleet-mcp',)
INTAKE = ['ariaxhan/fleet-mcp']
LANES = 2
PROMPT = ('fleet-mcp: one unified MCP server on Cloudflare plus a preregistered benchmark of its effect. '
          'Read AGENTS.md, PRD.md, and docs/execution-plan.md before any work. No em dashes in any writing. '
          'Never touch TBS data, repos, issues, or MCP content: personal-project corpus only. '
          'No build before gate G0, no "with" run before the preregistration freeze (bench-prereg-v1), '
          'no publication before independent verification. '
          'Verify on the real surface; a commit on main plus a surface check is done.')

PRODUCTION_VERSION_URL = 'https://mcp.ariaxhan.com/version'
ARCHIVE_PREFIXES = ('scripts/archive/', 'benchmark/data/')
WORKER_PREFIXES = ('src/', 'migrations/', 'sidecar/')
WORKER_FILES = frozenset({'wrangler.toml', 'tsconfig.json', 'package.json', 'package-lock.json'})
WORKSPACE_META_FILES = frozenset({'.nexus.py', '.gitignore'})
ARCHIVE_JOURNALS = ('index.jsonl', 'expected-runs.jsonl', 'acknowledgements.jsonl', 'destinations.jsonl')
HEX_SHA = re.compile(r'^[0-9a-f]{40}$')


def checkout(repo):
    return ROOT


def prompt(task, body):
    return PROMPT


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _fetch_version(url=PRODUCTION_VERSION_URL, timeout=15):
    req = urllib.request.Request(url, headers={'User-Agent': 'runner/1'})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read(65536).decode('utf-8'))


def _is_ancestor(repo_path, older, newer):
    out = subprocess.run(['git', 'merge-base', '--is-ancestor', older, newer],
                         cwd=str(repo_path), capture_output=True, text=True, timeout=30)
    return out.returncode == 0


def _check_archive_surface(repo_path, archive_root=None):
    """Return None when the installed Studio benchmark archive matches source and is live; else failure reason."""
    root = Path(archive_root) if archive_root is not None else Path(
        os.environ.get('FLEET_ARCHIVE_ROOT', str(Path.home() / 'Library/Application Support/fleet-mcp-archive')))
    src_tool = Path(repo_path) / 'scripts/archive/fleet_archive.py'
    installed = root / 'tool/fleet_archive.py'
    if src_tool.exists():
        if not installed.is_file():
            return f'installed archive tool missing at {installed}'
        if _sha256_file(installed) != _sha256_file(src_tool):
            return 'installed archive tool SHA-256 does not match scripts/archive/fleet_archive.py'
    for name in ARCHIVE_JOURNALS:
        jp = root / name
        if not jp.is_file() or jp.stat().st_size == 0:
            return f'live archive journal missing or empty: {name}'
    dests = set()
    for line in (root / 'destinations.jsonl').read_text().splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            return 'live archive destinations.jsonl is not valid JSONL'
        if row.get('name'):
            dests.add(row['name'])
    if len(dests) < 2:
        return f'live archive has fewer than 2 destinations ({len(dests)})'
    return None


def _check_worker_surface(repo_path, commit, fetch_version=_fetch_version, is_ancestor=_is_ancestor):
    """Return None when production mcp.ariaxhan.com serves commit (or a descendant); else failure reason."""
    try:
        info = fetch_version()
    except Exception as exc:  # noqa: BLE001
        return f'production version probe failed ({PRODUCTION_VERSION_URL}): {exc}'
    if not isinstance(info, dict) or info.get('environment') != 'production':
        return f'production version probe returned unexpected payload: {info!r}'
    serving = str(info.get('commit') or '').strip()
    if not HEX_SHA.match(serving):
        return f'production version probe returned invalid commit: {serving!r}'
    if not is_ancestor(repo_path, commit, serving):
        return f'production {PRODUCTION_VERSION_URL} serves {serving[:12]}, which does not include {commit[:12]}'
    return None


def verify(task, result, path, since=0, *, fetch_version=_fetch_version, is_ancestor=_is_ancestor,
           archive_root=None, landed_paths=None, source_only_re=None, deployment_pending_cls=None):
    """Verify real fleet-mcp consumer surfaces (Studio archive and/or production Worker) for landed commits."""
    if landed_paths is None or source_only_re is None or deployment_pending_cls is None:
        from runner_sdk import loop
        landed_paths = landed_paths or loop.landed_paths
        source_only_re = source_only_re or loop.SOURCE_ONLY_PATH
        deployment_pending_cls = deployment_pending_cls or loop.DeploymentPending
        _, commit = loop.parse_commit(result.get('commit') or '')
    else:
        raw_commit = str(result.get('commit') or '').strip()
        commit = raw_commit.split('@', 1)[-1] if '@' in raw_commit else raw_commit

    live_url = str(result.get('live_url') or '').strip()
    parsed = urllib.parse.urlsplit(live_url)
    is_github = parsed.hostname == 'github.com' and parsed.path.startswith('/')
    is_prod_probe = parsed.hostname == 'mcp.ariaxhan.com' and parsed.path in ('/version', '/health')
    if not commit or not (is_github or is_prod_probe):
        return NotImplemented

    files = sorted(landed_paths(path, commit, since))
    product = [f for f in files if not source_only_re.search(f)]
    if not product:
        return None

    archive_files = [f for f in product if f.startswith(ARCHIVE_PREFIXES)]
    worker_files = [f for f in product if f in WORKER_FILES or f.startswith(WORKER_PREFIXES)]
    other_files = [f for f in product if f not in archive_files and f not in worker_files
                   and f not in WORKSPACE_META_FILES]
    if other_files:
        return NotImplemented

    if archive_files:
        why = _check_archive_surface(path, archive_root=archive_root)
        if why:
            raise deployment_pending_cls(f'archive surface check failed for {commit[:12]}: {why}')
    if worker_files or is_prod_probe:
        why = _check_worker_surface(path, commit, fetch_version=fetch_version, is_ancestor=is_ancestor)
        if why:
            raise deployment_pending_cls(why)
    return None
