#!/usr/bin/env node
// Bounded scheduled suite, no caller-supplied commands or workspace paths.
import { execFileSync, spawnSync } from 'node:child_process';
import { createHash, createPrivateKey, randomUUID } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync, existsSync, realpathSync, lstatSync, readdirSync } from 'node:fs';
import { dirname, join, resolve, relative, isAbsolute } from 'node:path';
import ts from 'typescript';
import { homedir, platform, arch, release } from 'node:os';
import { fileURLToPath } from 'node:url';
import { signRequest } from './sign.mjs';
const ROOT = realpathSync(join(dirname(fileURLToPath(import.meta.url)), '..'));
const hash = value => createHash('sha256').update(value).digest('hex');
/** Hash all installed compiler inputs, including declarations and package resolution metadata.
 * Design limits bound traversal and fail closed instead of returning a partial fingerprint.
 */
export function installedDependencyHash(root) {
  const directory = join(root, 'node_modules');
  const digest = createHash('sha256');
  let files = 0, total = 0, entries = 0;
  const visit = (path, relative, depth) => {
    if (depth > 64) throw new Error('dependency_depth_limit');
    if (++entries > 200000) throw new Error('dependency_entry_limit');
    const stat = lstatSync(path);
    if (stat.isSymbolicLink()) throw new Error('symlink_dependency');
    if (stat.isDirectory()) {
      for (const name of readdirSync(path).sort()) {
        // npm executable links and disposable caches are not compiler inputs.
        if (name === '.bin' || name === '.cache') continue;
        visit(join(path, name), relative ? relative + '/' + name : name, depth + 1);
      }
      return;
    }
    if (!stat.isFile()) throw new Error('unsupported_dependency_input');
    // Include extensionless launchers and native runtime inputs as well as sources.
    if (++files > 100000 || (total += stat.size) > 512 * 1024 * 1024) throw new Error('dependency_size_limit');
    const content = readFileSync(path);
    digest.update(JSON.stringify([relative, hash(content)]));
  };
  visit(directory, '', 0);
  return digest.digest('hex');
}
export function workspaceInputHash(root, paths) {
  return hash(JSON.stringify([...paths].sort().map(path => {
    const parts = path.split('/');
    if (parts.some(part => !part || part === '.' || part === '..')) throw new Error('invalid_workspace_input');
    try {
      for (let i = 1; i <= parts.length; i++) {
        if (lstatSync(join(root, ...parts.slice(0,i))).isSymbolicLink()) throw new Error('symlink_workspace_input');
      }
      return [path, hash(readFileSync(join(root, path)))];
    } catch (e) { if (e.code === 'ENOENT') return [path, 'deleted']; throw e; }
  })));
}
/** Fingerprint the compiler's actual reads, including ignored sources and extended configs.
 * Guard every filesystem operation so compiler resolution cannot read external inputs.
 */
export function compilerInputHash(root) {
  root = realpathSync(root);
  const inputs = new Map();
  let total = 0, reads = 0, entries = 0;
  const guard = (path, directoryProbe = false) => {
    const absolute = resolve(root, path), local = relative(root, absolute);
    if (local === '..' || local.startsWith('../') || isAbsolute(local)) {
      // TypeScript probes absent ancestor package directories during normal resolution.
      if (directoryProbe) return absolute;
      if (!existsSync(absolute)) return undefined;
      throw new Error('outside_compiler_input');
    }
    const parts = local.split('/').filter(Boolean);
    for (let i=1; i<=parts.length; i++) {
      try {
        if (lstatSync(join(root,...parts.slice(0,i))).isSymbolicLink()) throw new Error('symlink_compiler_input');
      } catch (e) { if (e.code === 'ENOENT' || e.code === 'ENOTDIR') return absolute; throw e; }
    }
    return absolute;
  };
  const readFile = path => {
    const safe = guard(path);
    if (!safe) return undefined;
    let bytes;
    try { bytes = readFileSync(safe); } catch(e) { if (e.code === 'ENOENT' || e.code === 'ENOTDIR') return undefined; throw e; }
    if (++reads > 200000 || (total += bytes.length) > 512*1024*1024) throw new Error('compiler_input_limit');
    inputs.set(relative(root,safe),hash(bytes));
    return bytes.toString('utf8');
  };
  const isKind = (path, kind) => {
    const safe = guard(path,kind==='isDirectory'); if (!safe) return false;
    try { return lstatSync(safe)[kind](); } catch(e) { if (e.code === 'ENOENT' || e.code === 'ENOTDIR') return false; throw e; }
  };
  const fileExists = path => isKind(path,'isFile');
  const directoryExists = path => isKind(path,'isDirectory');
  const realpath = path => { const safe=guard(path); return safe ? realpathSync(safe) : resolve(root,path); };
  const getEntries = path => {
    const safe=guard(path), files=[], directories=[];
    if (!safe || !directoryExists(safe)) return {files,directories};
    for (const name of readdirSync(safe).sort()) {
      if (++entries > 200000) throw new Error('compiler_entry_limit');
      const child=join(safe,name), stat=lstatSync(child);
      if (stat.isSymbolicLink()) throw new Error('symlink_compiler_input');
      if (stat.isFile()) files.push(name);
      else if (stat.isDirectory()) directories.push(name);
    }
    return {files,directories};
  };
  const readDirectory = (path,extensions,excludes,includes,depth) => ts.matchFiles(path,extensions,excludes,includes,
    ts.sys.useCaseSensitiveFileNames,root,depth,getEntries,realpath);
  const configHost = {useCaseSensitiveFileNames:ts.sys.useCaseSensitiveFileNames,readDirectory,fileExists,readFile,
    getCurrentDirectory:()=>root,onUnRecoverableConfigFileDiagnostic:()=>{throw new Error('invalid_compiler_config');}};
  const parsed=ts.getParsedCommandLineOfConfigFile(join(root,'tsconfig.json'),{},configHost);
  if (!parsed) throw new Error('invalid_compiler_config');
  const host=ts.createCompilerHost(parsed.options);
  Object.assign(host,{readFile,fileExists,directoryExists,readDirectory,realpath,getCurrentDirectory:()=>root,
    getDirectories:path=>getEntries(path).directories.map(name=>join(path,name)),
    getSourceFile:(path,languageVersion)=>{const text=readFile(path);return text===undefined?undefined:ts.createSourceFile(path,text,languageVersion);}});
  ts.createProgram({rootNames:parsed.fileNames,options:parsed.options,projectReferences:parsed.projectReferences,host});
  return hash(JSON.stringify([...inputs].sort(([a],[b])=>a.localeCompare(b))));
}
const git = (...args) => execFileSync('git', ['-C', ROOT, ...args]);
export function computationIdentity() {
  // Include every tracked and untracked non-ignored file, including dirty bytes.
  const paths = git('ls-files', '-z', '--cached', '--others', '--exclude-standard').toString().split('\0').filter(Boolean).sort();
  const treeHash = hash(JSON.stringify({workspace:workspaceInputHash(ROOT, paths),compiler:compilerInputHash(ROOT)}));
  const runtime = { node: process.version, dependency_hash: installedDependencyHash(ROOT), compiler_hash: hash(readFileSync(join(ROOT, 'node_modules/typescript/lib/_tsc.js'))), typescript: JSON.parse(readFileSync(join(ROOT, 'node_modules/typescript/package.json'))).version };
  const environment = { platform: platform(), arch: arch(), release: release(), node: process.version,
    variables: Object.fromEntries(['LANG', 'LC_ALL', 'NODE_OPTIONS', 'TZ'].map(k => [k, hash(process.env[k] ?? '')])) };
  return { repo: 'ariaxhan/fleet-mcp', suite: 'fleet-mcp-typecheck', suite_version: '1', tree_hash: treeHash,
    lockfile_hash: hash(readFileSync(join(ROOT, 'package-lock.json'))), runtime_hash: hash(JSON.stringify(runtime)), environment_hash: hash(JSON.stringify(environment)) };
}
export function runSuite(logDir) {
  const identity = computationIdentity(), observed = new Date().toISOString();
  const result = spawnSync(process.execPath, ['node_modules/typescript/bin/tsc', '--noEmit'], { cwd: ROOT, timeout: 120000, encoding: 'utf8' });
  const output = (result.stdout ?? '') + (result.stderr ?? '');
  if (logDir) writeFileSync(join(logDir, 'latest-output.txt'), output);
  const after = computationIdentity();
  if (JSON.stringify(identity) !== JSON.stringify(after)) throw new Error('workspace_changed_during_suite');
  return { run_id: randomUUID(), identity, source_observed_at: observed, computed_at: new Date().toISOString(),
    passed: result.status === 0, exit_code: result.status ?? -1, output_hash: hash(output) };
}
/** Suite registry (PRD 2.6.5): the server sends only a name; argv lives here, versioned in git. */
export const SUITES = { 'fleet-mcp-typecheck': { repo: 'ariaxhan/fleet-mcp', run: runSuite } };
/** Runs a registered suite and preserves its receipt and outbox entry before any network action. */
export function runAndQueue(dir, suite = 'fleet-mcp-typecheck') {
  if (!SUITES[suite]) throw new Error('unknown_suite');
  mkdirSync(join(dir, 'verification-logs'), { recursive: true });
  const record = SUITES[suite].run(join(dir, 'verification-logs'));
  writeFileSync(join(dir, 'verification-logs', record.run_id + '.txt'), readFileSync(join(dir, 'verification-logs/latest-output.txt')));
  writeFileSync(join(dir, 'verification-logs', record.run_id + '.json'), JSON.stringify(record, null, 2));
  const outbox = join(dir, 'verification-outbox.json');
  const pending = existsSync(outbox) ? JSON.parse(readFileSync(outbox, 'utf8')) : [];
  pending.push(record); writeFileSync(outbox, JSON.stringify(pending));
  return record;
}
export async function pushPending(dir, origin, machineId, key, send = fetch) {
  const path = join(dir, 'verification-outbox.json');
  const pending = existsSync(path) ? JSON.parse(readFileSync(path, 'utf8')) : [];
  while (pending.length) {
    const body = JSON.stringify(pending[0]);
    const response = await send(origin + '/ingest/verification', { method: 'POST', body, redirect: 'manual', signal: AbortSignal.timeout(30000),
      headers: signRequest(key, machineId, 'POST', '/ingest/verification', body) });
    if (!response.ok) throw new Error(`verification_push_failed:${response.status}`);
    pending.shift(); writeFileSync(path, JSON.stringify(pending));
  }
}
if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) {
  const [cmd, env] = process.argv.slice(2);
  if (cmd !== 'run' || !['staging', 'production'].includes(env)) throw new Error('usage: verification.mjs run staging|production');
  const dir = join(homedir(), 'Library/Application Support/fleet-sidecar', env);
  const cfg = JSON.parse(readFileSync(join(dir, 'config.json'), 'utf8'));
  const expected = `https://fleet-mcp${env === 'staging' ? '-staging' : ''}.ariaxhan.workers.dev`;
  const canonical = env === 'staging' ? 'https://staging-mcp.ariaxhan.com' : 'https://mcp.ariaxhan.com';
  if (![expected, canonical].includes(cfg.origin) || realpathSync(cfg.checkouts['ariaxhan/fleet-mcp']) !== ROOT) throw new Error('unregistered_checkout');
  const record = runAndQueue(dir);
  const key = createPrivateKey({ key: Buffer.from(execFileSync('security', ['find-generic-password', '-s', `fleet-sidecar-machine-key-${env}`, '-a', cfg.machine_id, '-w'], { encoding: 'utf8' }).trim(), 'base64'), format: 'der', type: 'pkcs8' });
  await pushPending(dir, cfg.origin, cfg.machine_id, key);
  console.log(JSON.stringify(record));
}
