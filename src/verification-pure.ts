import { sha256Hex } from './auth';
import { CoreError } from './core';

// Versions cover the implementation and all fixed configuration of each pure checker.
export const PURE_CHECKS = [
  { name: 'json-parse', version: '1', kind: 'pure', description: 'Strict UTF-8 JSON syntax.', input_kinds: ['bytes'] },
  { name: 'em-dash-scan', version: '1', kind: 'pure', description: 'Reject Unicode U+2014.', input_kinds: ['bytes'] },
  { name: 'copy-slot-scan', version: '1', kind: 'pure', description: 'Reject TODO, TBD, FIXME, lorem ipsum, and brace copy placeholders.', input_kinds: ['bytes'] },
  { name: 'md5', version: '1', kind: 'pure', description: 'Compute the MD5 checksum of exact bytes (not a security digest).', input_kinds: ['bytes'] },
] as const;
export const PURE_RUNTIME = 'fleet-pure-js-utf8-v1';
export const MAX_PURE_BYTES = 1024 * 1024; // Design limit.

/** MD5 over bytes, independent of host crypto algorithms. Used only as a requested checksum. */
export function md5(bytes: Uint8Array): string {
  const n = Math.ceil((bytes.length + 9) / 64) * 64;
  const padded = new Uint8Array(n); padded.set(bytes); padded[bytes.length] = 128;
  const view = new DataView(padded.buffer);
  view.setUint32(n - 8, (bytes.length * 8) >>> 0, true);
  view.setUint32(n - 4, Math.floor(bytes.length / 0x20000000), true);
  let a0 = 0x67452301, b0 = 0xefcdab89, c0 = 0x98badcfe, d0 = 0x10325476;
  const shifts = [7,12,17,22,5,9,14,20,4,11,16,23,6,10,15,21];
  for (let start = 0; start < n; start += 64) {
    let a = a0, b = b0, c = c0, d = d0;
    for (let j = 0; j < 64; j++) {
      let f: number, g: number;
      if (j < 16) { f = (b & c) | (~b & d); g = j; }
      else if (j < 32) { f = (d & b) | (~d & c); g = (5*j + 1) % 16; }
      else if (j < 48) { f = b ^ c ^ d; g = (3*j + 5) % 16; }
      else { f = c ^ (b | ~d); g = (7*j) % 16; }
      const x = (a + f + Math.floor(Math.abs(Math.sin(j + 1)) * 0x100000000) + view.getUint32(start + 4*g, true)) | 0;
      const s = shifts[Math.floor(j/16)*4 + j%4];
      const next = (b + ((x << s) | (x >>> (32-s)))) | 0;
      a = d; d = c; c = b; b = next;
    }
    a0 = (a0+a)|0; b0 = (b0+b)|0; c0 = (c0+c)|0; d0 = (d0+d)|0;
  }
  return [a0,b0,c0,d0].map(x => [0,8,16,24].map(s => ((x >>> s)&255).toString(16).padStart(2,'0')).join('')).join('');
}

export function validatePureChecks(checks: unknown): string[] {
  if (!Array.isArray(checks) || !checks.length || checks.length > PURE_CHECKS.length
    || checks.some(n => typeof n !== 'string' || !PURE_CHECKS.some(c => c.name === n))
    || new Set(checks).size !== checks.length) throw new CoreError(400, 'unsupported_checks');
  return [...checks].sort();
}
export function suppliedBytes(value: unknown): Uint8Array<ArrayBuffer> {
  if (typeof value !== 'string') throw new CoreError(400, 'invalid_bytes');
  const bytes = new TextEncoder().encode(value);
  if (bytes.length > MAX_PURE_BYTES) throw new CoreError(413, 'payload_too_large');
  return bytes;
}
export function suppliedInputBytes(input: any): Uint8Array<ArrayBuffer> {
  if (input?.bytes_base64 === undefined) return suppliedBytes(input?.bytes);
  if (input.bytes !== undefined || typeof input.bytes_base64 !== 'string'
    || input.bytes_base64.length > Math.ceil(MAX_PURE_BYTES / 3) * 4
    || input.bytes_base64.length % 4 !== 0 || !/^[A-Za-z0-9+/]*={0,2}$/.test(input.bytes_base64)) throw new CoreError(400, 'invalid_bytes');
  const binary = atob(input.bytes_base64);
  if (btoa(binary) !== input.bytes_base64) throw new CoreError(400, 'invalid_bytes');
  if (binary.length > MAX_PURE_BYTES) throw new CoreError(413, 'payload_too_large');
  return Uint8Array.from(binary, c => c.charCodeAt(0));
}
export async function pureIdentity(bytes: Uint8Array<ArrayBuffer>, checks: unknown) {
  if (bytes.length > MAX_PURE_BYTES) throw new CoreError(413, 'payload_too_large');
  const selected = validatePureChecks(checks);
  return { kind: 'pure', input_hash: await sha256Hex(bytes),
    checks: selected.map(name => ({ name, version: PURE_CHECKS.find(c => c.name === name)!.version })), runtime: PURE_RUNTIME };
}
export async function executePureChecks(bytes: Uint8Array<ArrayBuffer>, checks: unknown) {
  const identity = await pureIdentity(bytes, checks);
  let text: string | undefined;
  try { text = new TextDecoder('utf-8', { fatal: true }).decode(bytes); } catch { /* Text check failure below. */ }
  const results = identity.checks.map(({ name, version }) => {
    if (name === 'md5') return { name, version, passed: true, evidence: { md5: md5(bytes), bytes: bytes.length } };
    if (text === undefined) return { name, version, passed: false, evidence: { reason: 'invalid_utf8' } };
    if (name === 'json-parse') {
      try { JSON.parse(text); return { name, version, passed: true, evidence: {} }; }
      catch { return { name, version, passed: false, evidence: { reason: 'invalid_json' } }; }
    }
    const pattern = name === 'em-dash-scan' ? /\u2014/g : /\b(?:TODO|TBD|FIXME)\b|lorem ipsum|\{\{[^{}\r\n]+\}\}/gi;
    const matches = [...text.matchAll(pattern)];
    return { name, version, passed: matches.length === 0, evidence: { count: matches.length,
      first_failing_line: matches.length ? text.slice(0, matches[0].index).split('\n').length : null } };
  });
  return { identity, identity_hash: await sha256Hex(JSON.stringify(identity)), passed: results.every(r => r.passed), results };
}

import type { Env } from './handler';
import type { Caller } from './auth';
import { PERSONAL_SOURCE_REPOS, type Outcome } from './core';
import { lookupResult, storeResult } from './cache';

export function listChecks(c: Caller): Outcome {
  if (!c.capabilities.includes('verify:check')) throw new CoreError(403, 'forbidden');
  return { body: { checks: PURE_CHECKS } };
}
async function servePure(env: Env, c: Caller, input: any, now: Date, compute: boolean): Promise<Outcome> {
  if (!c.capabilities.includes('verify:check')) throw new CoreError(403, 'forbidden');
  const repo = input?.repo ?? 'ariaxhan/fleet-mcp';
  if (!PERSONAL_SOURCE_REPOS.includes(repo) || !c.sourceRepos.includes(repo)) throw new CoreError(404, 'not_found');
  if (typeof (input?.force ?? false) !== 'boolean' || typeof (input?.allow_stale ?? false) !== 'boolean'
    || (input?.max_age_s !== undefined && (!Number.isFinite(input.max_age_s) || input.max_age_s < 0))
    || (input?.consistency !== undefined && !['cached','validated','strong'].includes(input.consistency))) throw new CoreError(400, 'invalid_input');
  const bytes = suppliedInputBytes(input), names = validatePureChecks(input.checks);
  const inputHash = await sha256Hex(bytes), configHash = await sha256Hex(JSON.stringify({ repo }));
  const runtime = `${env.BUILD_SHA ?? 'development'}:${PURE_RUNTIME}`;
  const records = [];
  for (const name of names) {
    const check = PURE_CHECKS.find(c => c.name === name)!;
    const identity = { input_hash: inputHash, check_name: name, check_version: check.version, config_hash: configHash, runtime, repo };
    // The fixed configuration binds the result to its authorized repo.
    let stored = input.force || input.consistency === 'validated' ? null : await lookupResult(env, c, 'pure_byte_check', identity,
      { maxAgeS: input.max_age_s, allowStale: false }, now).catch(e => { if (e.code === 'freshness_unmet' && compute) return null; throw e; });
    if (!stored && !compute) return { body: { cache_status: 'miss', reason: 'identity_not_observed', identity } };
    if (!stored) {
      const result = (await executePureChecks(bytes, [name])).results[0];
      stored = await storeResult(env, c, 'pure_byte_check', identity, result, now.toISOString(), now, { force: !!input.force });
    }
    records.push({ ...stored, identity, served_at: now.toISOString() });
  }
  return { body: { kind: 'pure', input_hash: inputHash, passed: records.every(r => (r.result as any).passed),
    cache_status: records.every(r => r.cache_status === 'hit') ? 'hit' : 'miss', records, served_at: now.toISOString() } };
}
export const pureCheck = (env: Env, c: Caller, input: any, now: Date) => servePure(env, c, input, now, true);
export async function pureGet(env: Env, c: Caller, input: any, now: Date): Promise<Outcome> {
  if (!c.capabilities.includes('verify:check')) throw new CoreError(403, 'forbidden');
  if (typeof (input?.force ?? false) !== 'boolean' || typeof (input?.allow_stale ?? false) !== 'boolean') throw new CoreError(400, 'invalid_input');
  if (input?.force) return { body: { cache_status:'miss', reason:'forced_rerun_required' } };
  const filter = input?.checks === undefined ? undefined : validatePureChecks(input.checks);
  const hash = input?.identity_hash ?? (typeof input?.identity === 'string' ? input.identity : undefined);
  if (hash !== undefined && (typeof hash !== 'string' || !/^[a-f0-9]{64}$/.test(hash))) throw new CoreError(400, 'invalid_identity');
  let i = input?.identity;
  if (hash !== undefined) {
    const row = await env.DB.prepare(`SELECT identity AS identity_json FROM computed_results WHERE tenant_id=? AND namespace_id=?
      AND result_class='pure_byte_check' AND identity_hash=? ORDER BY computed_at DESC, rowid DESC LIMIT 1`)
      .bind(c.tenantId,c.namespaceId,hash).first<{identity_json:string}>();
    if (!row) return { body: { cache_status:'miss', reason:'identity_not_observed' } };
    i = JSON.parse(row.identity_json);
  }
  if (!i) return servePure(env, c, input, now, false);
  if (!i || typeof i !== 'object' || Array.isArray(i)) throw new CoreError(400, 'invalid_identity');
  if (!PERSONAL_SOURCE_REPOS.includes(i.repo) || !c.sourceRepos.includes(i.repo)) throw new CoreError(404, 'not_found');
  if (filter && !filter.includes(i.check_name)) return { body: { cache_status:'miss', reason:'check_filter_mismatch' } };
  const check = PURE_CHECKS.find(c => c.name === i.check_name);
  const expectedConfig = await sha256Hex(JSON.stringify({ repo: i.repo }));
  if (!check || i.check_version !== check.version || i.config_hash !== expectedConfig
    || !/^[a-f0-9]{64}$/.test(i.input_hash ?? '') || i.runtime !== `${env.BUILD_SHA ?? 'development'}:${PURE_RUNTIME}`)
    return { body: { cache_status: 'miss', reason: 'identity_not_observed' } };
  if (input.max_age_s !== undefined && (!Number.isFinite(input.max_age_s) || input.max_age_s < 0)) throw new CoreError(400, 'invalid_input');
  if (input.consistency !== undefined && !['cached','validated','strong'].includes(input.consistency)) throw new CoreError(400, 'invalid_input');
  if (input.consistency === 'validated') throw new CoreError(409, 'freshness_unmet', { reason: 'bytes_required_for_revalidation' });
  const stored = await lookupResult(env, c, 'pure_byte_check', i, { maxAgeS: input.max_age_s, allowStale: false }, now);
  return { body: stored ? { kind:'pure', ...stored, identity:i, served_at:now.toISOString() }
    : { cache_status:'miss', reason:'identity_not_observed' } };
}
