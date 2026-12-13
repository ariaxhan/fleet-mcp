import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { executePureChecks, md5, suppliedBytes, pureIdentity, MAX_PURE_BYTES } from '../src/verification-pure';
const bytes = (s: string) => new TextEncoder().encode(s);
test('server byte checks return concrete failure evidence', async () => {
  const result = await executePureChecks(bytes('good\nTODO {{copy}} \u2014'), ['json-parse','em-dash-scan','copy-slot-scan','md5']);
  assert.equal(result.passed, false);
  assert.equal(result.results.find(r => r.name === 'em-dash-scan')?.evidence.first_failing_line, 2);
  assert.equal(result.results.find(r => r.name === 'copy-slot-scan')?.evidence.count, 2);
  assert.equal(result.results.find(r => r.name === 'json-parse')?.evidence.reason, 'invalid_json');
  assert.equal((await executePureChecks(bytes('{"hello":true}'), ['json-parse','em-dash-scan','copy-slot-scan'])).passed, true);
});
test('MD5 handles empty, block boundaries and non-ASCII bytes', () => {
  for (const s of ['', 'a', 'abc', 'x'.repeat(55), 'x'.repeat(56), 'x'.repeat(64), 'x'.repeat(1000), 'hello 世界']) {
    assert.equal(md5(bytes(s)), createHash('md5').update(s).digest('hex'));
  }
});
test('identity is canonical, complete and byte-sensitive', async () => {
  const a = await executePureChecks(bytes('{}'), ['md5','json-parse']);
  assert.equal(a.identity_hash, (await executePureChecks(bytes('{}'), ['json-parse','md5'])).identity_hash);
  assert.notEqual(a.identity_hash, (await executePureChecks(bytes('{ }'), ['md5','json-parse'])).identity_hash);
  assert.notEqual(a.identity_hash, (await executePureChecks(bytes('{}'), ['md5'])).identity_hash);
  assert.equal(a.identity.runtime, 'fleet-pure-js-utf8-v1');
  assert.deepEqual(a.identity.checks, [{ name:'json-parse',version:'1' },{ name:'md5',version:'1' }]);
});
test('invalid UTF-8 cannot pass text checks and unsupported input fails closed', async () => {
  const r = await executePureChecks(new Uint8Array([255]), ['json-parse','em-dash-scan']);
  assert.equal(r.passed, false);
  assert.ok(r.results.every(r => r.evidence.reason === 'invalid_utf8'));
  await assert.rejects(pureIdentity(bytes(''), ['shell']), /unsupported_checks/);
  await assert.rejects(pureIdentity(bytes(''), ['md5','md5']), /unsupported_checks/);
  assert.throws(() => suppliedBytes('x'.repeat(MAX_PURE_BYTES + 1)), /payload_too_large/);
  assert.throws(() => suppliedBytes({}), /invalid_bytes/);
});

import { setup } from './harness';
import type { Caller } from '../src/auth';
import { pureCheck, pureGet } from '../src/verification-pure';
const caller: Caller = { tokenId:'pure',principalId:'pure',tenantId:'personal',namespaceId:'personal-docs',capabilities:['verify:check'],sourceRepos:['ariaxhan/fleet-mcp'],policyRevision:1 };
test('shared computation storage misses byte, checker and runtime changes; force preserves history', async () => {
  const { env, db } = await setup();
  const now = new Date(), input = { bytes:'{}', checks:['json-parse'] };
  const a = (await pureCheck(env, caller, input, now)).body as any;
  const b = (await pureCheck(env, caller, input, now)).body as any;
  assert.equal(a.cache_status, 'miss'); assert.equal(b.cache_status, 'hit');
  assert.equal(a.records[0].run_id, b.records[0].run_id);
  assert.equal((await pureGet(env, caller, { ...input, bytes:'bad' }, now)).body.cache_status, 'miss');
  assert.equal((await pureGet(env, caller, { ...input, checks:['md5'] }, now)).body.cache_status, 'miss');
  const forced = (await pureCheck(env, caller, { ...input, force:true }, now)).body as any;
  assert.notEqual(forced.records[0].run_id, a.records[0].run_id);
  assert.equal((db.prepare('SELECT COUNT(*) AS n FROM computed_results').get() as any).n, 2);
  env.BUILD_SHA = 'changed';
  assert.equal((await pureGet(env, caller, input, now)).body.cache_status, 'miss');
  await assert.rejects(pureCheck(env, {...caller,sourceRepos:[]}, input, now), /not_found/);
});
test('identity-only lookup validates repo configuration and never weakens missing identity fields', async () => {
  const {env} = await setup(); const now = new Date();
  const r = (await pureCheck(env,caller,{bytes:'{}',checks:['json-parse']},now)).body as any;
  const identity = r.records[0].identity;
  assert.equal((await pureGet(env,caller,{identity},now)).body.cache_status,'hit');
  assert.equal((await pureGet(env,caller,{identity:{...identity,runtime:undefined}},now)).body.cache_status,'miss');
  assert.equal((await pureGet(env,caller,{identity:{...identity,config_hash:'0'.repeat(64)}},now)).body.cache_status,'miss');
  await assert.rejects(pureGet(env, {...caller,namespaceId:'other'}, {identity,max_age_s:-1}, now), /invalid_input/);
  assert.equal((await pureGet(env,{...caller,namespaceId:'other'},{identity},now)).body.cache_status,'miss');
});
test('hash lookup reauthorizes stored identity and honors checks without computing', async () => {
  const {env,db} = await setup(); const now = new Date();
  const r = (await pureCheck(env,caller,{bytes:'{}',checks:['json-parse']},now)).body as any;
  const identity = r.records[0].identity, identity_hash = r.records[0].identity_hash;
  assert.equal((await pureGet(env,caller,{identity_hash},now)).body.cache_status,'hit');
  assert.equal((await pureGet(env,caller,{identity:identity_hash,checks:['json-parse']},now)).body.cache_status,'hit');
  assert.equal((await pureGet(env,caller,{identity_hash,checks:['md5']},now)).body.cache_status,'miss');
  assert.equal((await pureGet(env,caller,{identity,checks:['md5']},now)).body.cache_status,'miss');
  assert.equal((await pureGet(env,caller,{identity_hash,force:true},now)).body.cache_status,'miss');
  assert.equal((await pureGet(env,{...caller,namespaceId:'other'},{identity_hash},now)).body.cache_status,'miss');
  await assert.rejects(pureGet(env,{...caller,sourceRepos:[]},{identity_hash},now), /not_found/);
  assert.equal((db.prepare('SELECT COUNT(*) AS n FROM computed_results').get() as any).n,1);
});
test('base64 supplies exact binary bytes and rejects ambiguous encodings', async()=>{
  const {env}=await setup(); const now=new Date();
  const result=(await pureCheck(env,caller,{bytes_base64:'/wA=',checks:['md5','json-parse']},now)).body as any;
  assert.equal(result.records.find((r:any)=>r.identity.check_name==='md5').result.evidence.md5,createHash('md5').update(new Uint8Array([255,0])).digest('hex'));
  assert.equal(result.records.find((r:any)=>r.identity.check_name==='json-parse').result.evidence.reason,'invalid_utf8');
  for(const input of [{bytes:'a',bytes_base64:'YQ=='},{bytes_base64:'YQ'},{bytes_base64:'YR=='},{bytes_base64:' YQ=='}]) {
    await assert.rejects(pureCheck(env,caller,{...input,checks:['md5']},now),/invalid_bytes/);
  }
});
