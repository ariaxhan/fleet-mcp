// Operational corpus ingestion only. This does not run a benchmark or freeze a preregistration.
import { readFileSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { pathToFileURL } from 'node:url';
const repos = new Set(['fleet-mcp','nexus-office','the-tradition-harness','kernel-claude','renderstate','personalsite','llm-bench','modelmind','modelmind-site','drift-station','history-chronoscope','living-clay'].map(x => `ariaxhan/${x}`));
const hash = x => createHash('sha256').update(x).digest('hex');
export function prepareSeed(manifest, readSource) {
  if (manifest?.schema !== 'fleet.corpus-seed/v1' || !Array.isArray(manifest.entries) || !manifest.entries.length) throw Error('invalid_seed_manifest');
  // Validate the complete manifest before opening any source, including later entries.
  for (const entry of manifest.entries) {
    if (!repos.has(entry.source?.repo)) throw Error('source_not_allowlisted');
    if (!['doc','exemplar','brief'].includes(entry.kind) || !/^[a-f0-9]{40}$/.test(entry.source.commit ?? '') || !/^[\w./-]{1,256}$/.test(entry.source.path ?? '') || entry.source.path.includes('..') || !/^[a-f0-9]{64}$/.test(entry.sha256 ?? '')) throw Error('invalid_seed_entry');
  }
  const seen = new Set();
  return manifest.entries.map(entry => {
    const identity = `${entry.kind}:${entry.source.repo}/${entry.source.path}`;
    if (seen.has(identity)) throw Error('duplicate_seed_entry');
    seen.add(identity);
    const bytes = readSource(entry.source);
    if (hash(bytes) !== entry.sha256) throw Error('source_hash_mismatch');
    const body = Buffer.from(bytes).toString('utf8');
    const base = { source: entry.source, source_observed_at: manifest.source_observed_at, idempotency_key: `seed-${hash(JSON.stringify(entry))}` };
    if (Number.isNaN(Date.parse(base.source_observed_at))) throw Error('invalid_source_observed_at');
    if (entry.kind === 'brief') {
      const content = entry.brief ?? JSON.parse(body);
      if (typeof content.goal !== 'string' || !Array.isArray(content.inputs) || !Array.isArray(content.acceptance)) throw Error('invalid_brief_seed');
      const { goal, inputs, acceptance, constraints, source_ref } = content;
      return { entry, path: '/v1/briefs/create', input: {goal, inputs, acceptance, constraints, source_ref, ...base} };
    }
    return { entry, path: '/v1/refs/publish', input: {kind: entry.kind, name: entry.name, body, change_note: 'Seed committed personal corpus manifest', ...base} };
  });
}
export async function publishSeed(entries, origin, token, fetcher = fetch) {
  const url = new URL(origin);
  if (url.protocol !== 'https:' || url.username || url.password || !token) throw Error('https_origin_and_token_required');
  const results = [];
  for (const item of entries) {
    const response = await fetcher(new URL(item.path, url), {method:'POST', redirect:'error', headers:{authorization:`Bearer ${token}`, 'content-type':'application/json'}, body:JSON.stringify(item.input)});
    const result = await response.json();
    if (!response.ok) {
      const error = new Error(`seed_publish_failed:${response.status}:${result.error ?? 'unknown'}`);
      error.completed = results;
      throw error;
    }
    results.push({entry:item.entry, result});
  }
  return results;
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [manifestPath, checkoutMapPath, origin, receiptPath] = process.argv.slice(2);
  if (!manifestPath || !checkoutMapPath) throw Error('Usage: node scripts/corpus-seed.mjs manifest.json checkout-map.json [https-origin receipt.json]');
  const manifest = JSON.parse(readFileSync(manifestPath,'utf8'));
  const checkoutMap = JSON.parse(readFileSync(checkoutMapPath,'utf8'));
  const entries = prepareSeed(manifest, source => {
    const checkout = checkoutMap[source.repo];
    if (typeof checkout !== 'string') throw Error('missing_explicit_checkout');
    return execFileSync('git',['-C',checkout,'show',`${source.commit}:${source.path}`],{maxBuffer:1024*1024});
  });
  if (!origin) console.log(JSON.stringify({dry_run:true, entries},null,2));
  else {
    if (!receiptPath) throw Error('receipt_path_required');
    try {
      const results = await publishSeed(entries,origin,process.env.FLEET_SEED_TOKEN);
      writeFileSync(receiptPath,JSON.stringify({manifest_sha256:hash(readFileSync(manifestPath)),results},null,2)+'\n');
    } catch (error) {
      writeFileSync(receiptPath,JSON.stringify({manifest_sha256:hash(readFileSync(manifestPath)),completed:error.completed ?? [],error:error.message},null,2)+'\n');
      throw error;
    }
  }
}
