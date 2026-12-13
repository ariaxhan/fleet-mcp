// Functional acceptance against the real Worker HTTP handler and pinned personal Git bytes.
// This is local acceptance, not a deployment, preregistration, or benchmark arm.
// Run: npx tsx scripts/context-proof.ts docs/context/evidence/local-surface.json
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { setup } from '../tests/harness';
import { handle } from '../src/handler';
import { prepareSeed, publishSeed } from './corpus-seed.mjs';
import { applyDelta } from '../src/delta';
const { env, db, tokens, call } = await setup();
db.prepare("UPDATE tokens SET capabilities = ? WHERE principal_id = 'publisher'")
  .run(JSON.stringify(['admin','context:read','context:publish','brief:read','brief:write','brief:record','handoff:read']));
const manifestBytes = readFileSync('corpus/seed-manifest.json');
const manifest = JSON.parse(manifestBytes.toString());
const entries = prepareSeed(manifest, source => execFileSync('git',['show',`${source.commit}:${source.path}`]));
const fetcher: typeof fetch = async (url, init) => handle(new Request(String(url),init),env);
const implementationFiles = ['src/core.ts','src/brief.ts','src/handler.ts','src/mcp.ts','migrations/0018_briefs.sql'];
const implementationHashes = Object.fromEntries(implementationFiles.map(path => [path,createHash('sha256').update(readFileSync(path)).digest('hex')]));
const receipt: any = { implementation_sha256:implementationHashes, purpose:'local functional acceptance, not a benchmark or deployment', observed_at:new Date().toISOString(),
  source_checkout:execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim(),
  manifest_sha256:createHash('sha256').update(manifestBytes).digest('hex'), seed:[], checks:[] };
try {
  receipt.seed = await publishSeed(entries,'https://fixture',tokens.publisher,fetcher);
  const replay = await publishSeed(entries,'https://fixture',tokens.publisher,fetcher);
  assert.ok(replay.every(x=>x.result.replayed));
  const exemplar = receipt.seed.find((x:any)=>x.entry.kind==='exemplar');
  const name = exemplar.result.name;
  const first = await call(tokens.publisher,`/v1/exemplars/get?name=${encodeURIComponent(name)}`);
  const revisedBody = first.body.body+'\nPersonal resource surface acceptance.\n';
  const revised = await call(tokens.publisher,'/admin/ref/publish',{kind:'exemplar',name,body:revisedBody,
    source:exemplar.entry.source,source_observed_at:manifest.source_observed_at,base_version:1,
    change_note:'Local fixture revision',idempotency_key:'proof-reference-002'});
  assert.equal(revised.status,201);
  const diff = await call(tokens.publisher,`/v1/exemplars/diff?name=${encodeURIComponent(name)}&since_version=1`);
  assert.equal(applyDelta(first.body.body,diff.body.unified_diff),revisedBody);
  receipt.checks.push({name:'exemplar_admin_publish_and_exact_delta',from_version:1,to_version:2,content_hash:revised.body.content_hash});
  const brief = receipt.seed.find((x:any)=>x.entry.kind==='brief').result;
  const revision = await call(tokens.publisher,'/v1/briefs/revise',{brief_id:brief.id,base_version:1,
    changes:{goal:'Verify the personal corpus control plane'},change_note:'Local fixture revision',idempotency_key:'proof-brief-002'});
  assert.equal(revision.status,201);
  const run = await call(tokens.publisher,'/v1/briefs/run',{brief_id:brief.id,brief_version:1,outcome:'done',summary:'Local original-version verification',duration_s:0,idempotency_key:'proof-run-001'});
  assert.equal(run.status,201);
  const current = await call(tokens.publisher,`/v1/briefs/get?id=${brief.id}`);
  assert.equal(current.body.version,2);assert.equal(current.body.runs.length,1);assert.equal(current.body.runs[0].brief_version,1);
  const old = await call(tokens.publisher,`/v1/briefs/get?id=${brief.id}&version=1&include_runs=false`);
  const delta = await call(tokens.publisher,`/v1/briefs/get?id=${brief.id}&since_version=1&include_runs=false`);
  const reconstructed = applyDelta(old.body.body_text,delta.body.delta.unified_diff);
  assert.equal(createHash('sha256').update(reconstructed).digest('hex'),current.body.content_hash);
  const history = await call(tokens.publisher,`/v1/handoff/history?brief_id=${brief.id}`);
  assert.equal(history.body.runs.length,1);
  receipt.checks.push({name:'brief_revision_exact_delta_and_separate_run_history',id:brief.id,version:current.body.version,
    content_hash:current.body.content_hash,run_uri:run.body.uri,run_brief_version:1,
    body_versions:db.prepare("SELECT COUNT(*) AS n FROM versions WHERE kind='brief'").get()!.n});
  receipt.pass=true;
} finally {
  db.close();writeFileSync(process.argv[2]??'docs/context/evidence/local-surface.json',JSON.stringify(receipt,null,2)+'\n');
}
