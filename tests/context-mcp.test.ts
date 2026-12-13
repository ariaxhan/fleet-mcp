import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { setup } from './harness';
import { handle } from '../src/handler';
import { applyDelta } from '../src/delta';

test('personal Exemplar publish and Brief revise round trip through MCP tools and versioned resources', async () => {
  const { db, env, tokens } = await setup();
  db.prepare("UPDATE tokens SET capabilities = ? WHERE principal_id = 'publisher'")
    .run(JSON.stringify(['context:read','context:publish','brief:read','brief:write','brief:record','handoff:read']));
  const headers: Record<string,string> = {authorization:`Bearer ${tokens.publisher}`,'content-type':'application/json',accept:'application/json, text/event-stream'};
  let seq = 0;
  const rpc = async (method: string, params: unknown) => {
    const response = await handle(new Request('https://fixture/mcp',{method:'POST',headers,
      body:JSON.stringify({jsonrpc:'2.0',id:++seq,method,params})}),env);
    if (response.headers.has('mcp-session-id')) headers['mcp-session-id'] = response.headers.get('mcp-session-id')!;
    return await response.json() as any;
  };
  await rpc('initialize',{protocolVersion:'2025-06-18'});
  const call = async (name: string, args: unknown) => {
    const out = await rpc('tools/call',{name,arguments:args});
    assert.equal(out.result?.isError,false,JSON.stringify(out));
    return JSON.parse(out.result.content[0].text);
  };
  const resource = async (uri: string) => {
    const out = await rpc('resources/read',{uri});
    assert.ok(out.result?.contents,JSON.stringify(out));
    return JSON.parse(out.result.contents[0].text);
  };
  const source = {repo:'ariaxhan/fleet-mcp',commit:execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim(),path:'AGENTS.md'};
  const original = readFileSync('AGENTS.md','utf8');
  const first = {kind:'exemplar',name:'agent-rules',body:original,source,source_observed_at:new Date().toISOString(),change_note:'Seed personal reference',idempotency_key:'mcp-publish-001'};
  assert.equal((await call('ref_publish',first)).version,1);
  assert.equal((await call('ref_publish',first)).replayed,true);
  const changed = `${original}\nAdditional personal fixture requirement.\n`;
  assert.equal((await call('ref_publish',{...first,base_version:1,body:changed,idempotency_key:'mcp-publish-002'})).version,2);
  const name = 'agent-rules';
  assert.equal((await resource(`exemplar://${name}#1`)).body,original);
  assert.equal((await resource(`exemplar://${name}`)).body,changed);
  const delta = await call('exemplar_what_changed',{name,since_version:1});
  assert.equal(applyDelta(original,delta.unified_diff),changed);
  assert.equal((await call('exemplar_list',{})).exemplars?.length ?? (await call('exemplar_list',{})).resources?.length,1);
  const brief = await call('brief_create',{goal:'Implement personal reference paths',inputs:[],acceptance:['Versions and deltas work'],source,source_ref:'ariaxhan/fleet-mcp#19',idempotency_key:'mcp-brief-001'});
  const before = await resource(`brief://${brief.id}#1`);
  assert.equal((await call('brief_revise',{brief_id:brief.id,base_version:1,changes:{goal:'Implement and verify personal reference paths'},change_note:'Clarify verification',idempotency_key:'mcp-revise-001'})).version,2);
  const run = {brief_id:brief.id,brief_version:1,outcome:'done',summary:'Verified original brief',duration_s:0,idempotency_key:'mcp-record-001'};
  await call('brief_record_run',run); await call('brief_record_run',run);
  assert.equal((await resource(`run://${brief.id}/1`)).brief_version,1);
  const latest = await resource(`brief://${brief.id}`);
  assert.equal(latest.version,2); assert.equal(latest.runs.length,1);
  assert.equal((await resource(`brief://${brief.id}#1`)).content_hash,before.content_hash);
  const history = await call('handoff_get_run_history',{brief_id:brief.id});
  assert.equal(history.runs.length,1);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM versions WHERE kind='brief'").get()!.n,2);
});

test('control-plane admin aliases enforce grants, preserve history, accept canonical paths and hide brief events', async () => {
  const { db, tokens, call } = await setup();
  const source = {repo:'ariaxhan/fleet-mcp',commit:'c'.repeat(40),path:'AGENTS.md'};
  const input = {kind:'doc',source,body:'Original',change_note:'Initial',source_observed_at:new Date().toISOString(),idempotency_key:'admin-create-001'};
  assert.equal((await call(tokens.publisher,'/admin/ref/publish',input)).status,403);
  db.prepare("UPDATE tokens SET capabilities = ? WHERE principal_id = 'publisher'")
    .run(JSON.stringify(['admin','context:publish','context:read','brief:read','brief:write','brief:record']));
  assert.equal((await call(tokens.publisher,'/admin/ref/publish',input)).status,201);
  assert.equal((await call(tokens.publisher,'/v1/docs/get?path=ariaxhan/fleet-mcp/AGENTS.md')).body.body,'Original');
  const unchanged = {...input,base_version:1,idempotency_key:'admin-unchanged-001'};
  assert.equal((await call(tokens.publisher,'/admin/ref/publish',unchanged)).body.unchanged,true);
  assert.equal((await call(tokens.publisher,'/admin/ref/publish',{...input,body:'Revised',base_version:1,idempotency_key:'admin-revised-001'})).body.version,2);
  assert.equal((await call(tokens.publisher,'/admin/ref/publish',unchanged)).body.version,1);
  const boot = await call(tokens.reader,'/v1/changes');
  const brief = await call(tokens.publisher,'/v1/briefs/create',{goal:'Personal brief',inputs:[],acceptance:['Complete'],source_ref:'ariaxhan/fleet-mcp#19',idempotency_key:'admin-brief-001'});
  assert.equal(brief.status,201);
  const changes = await call(tokens.reader,`/v1/changes?cursor=${encodeURIComponent(boot.body.next_cursor)}`);
  assert.deepEqual(changes.body.events,[]);
  assert.equal((await call(tokens.publisher,'/admin/ref/retire',{...input,base_version:2,idempotency_key:'admin-retire-001'})).body.version,3);
  assert.equal((await call(tokens.publisher,'/v1/docs/get?path=ariaxhan/fleet-mcp/AGENTS.md')).status,410);
  assert.equal((await call(tokens.publisher,'/v1/docs/get?path=ariaxhan/fleet-mcp/AGENTS.md&version=1')).body.body,'Original');
});
