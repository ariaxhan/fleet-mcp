import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { handleMcp, MCP_PROTOCOL } from '../src/mcp';
import { handle } from '../src/handler';

test('Fleet MCP advertises full tools and routes job resources through protected reads',async()=>{
  const {db,env,tokens}=await setup();
  db.prepare("UPDATE tokens SET capabilities=? WHERE principal_id='fleet'").run(JSON.stringify(['fleet:read','preflight:probe']));
  const headers: Record<string,string>={authorization:`Bearer ${tokens.fleet}`,'content-type':'application/json',accept:'application/json, text/event-stream'};
  const rpc=async(method:string,params?:unknown)=>handleMcp(new Request('https://fixture/mcp',{method:'POST',headers,
    body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})}),env,handle);
  const init=await rpc('initialize',{protocolVersion:MCP_PROTOCOL});
  headers['mcp-session-id']=init.headers.get('mcp-session-id')!;
  const list=await (await rpc('tools/list')).json() as any;
  for (const name of ['fleet_get_job','fleet_list_jobs','fleet_wait_for','fleet_preflight']) assert.ok(list.result.tools.some((t:any)=>t.name===name));
  const templates=await (await rpc('resources/templates/list')).json() as any;
  assert.deepEqual(templates.result.resourceTemplates.map((t:any)=>t.uriTemplate),['flight://{id}','job://{id}']);
  const machine='m_'+'c'.repeat(32), id=crypto.randomUUID();
  db.prepare("INSERT INTO machines VALUES (?,'unused','personal','personal-docs','2026-01-01',NULL)").run(machine);
  db.prepare(`INSERT INTO connector_jobs(job_id,tenant_id,namespace_id,machine_id,kind,params_json,status,max_attempts,expires_at,created_at,updated_at)
    VALUES (?,'personal','personal-docs',?,'checkout_state','{"repo":"ariaxhan/fleet-mcp"}','done',3,'2099-01-01','2026-01-01','2026-01-01')`).run(id,machine);
  const resource=await (await rpc('resources/read',{uri:'job://'+id})).json() as any;
  assert.equal(JSON.parse(resource.result.contents[0].text).job.job_id,id);
  const invalid=await (await rpc('tools/call',{name:'fleet_preflight',arguments:{account:'local',needs:[123]}})).json() as any;
  assert.equal(invalid.error.code,-32602);
  const bad=await handle(new Request('https://fixture/v1/fleet/preflight',{method:'POST',headers,body:'{'}),env);
  assert.equal(bad.status,400);
});

test('Fleet integration preserves Handoff tools and Issue resources for combined callers',async()=>{
  const {db,env,tokens}=await setup();
  db.prepare("UPDATE tokens SET capabilities=? WHERE principal_id='fleet'").run(JSON.stringify(['fleet:read','issue:read','handoff:read','handoff:write']));
  const headers:Record<string,string>={authorization:`Bearer ${tokens.fleet}`,'content-type':'application/json',accept:'application/json, text/event-stream'};
  const rpc=async(method:string,params?:unknown)=>handleMcp(new Request('https://fixture/mcp',{method:'POST',headers,body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})}),env,handle);
  const init=await rpc('initialize',{protocolVersion:MCP_PROTOCOL});
  headers['mcp-session-id']=init.headers.get('mcp-session-id')!;
  const list=await (await rpc('tools/list')).json() as any;
  for(const name of ['fleet_get_job','fleet_wait_for','handoff_start_attempt','handoff_resume']) assert.ok(list.result.tools.some((t:any)=>t.name===name));
  const templates=await (await rpc('resources/templates/list')).json() as any;
  assert.deepEqual(templates.result.resourceTemplates.map((t:any)=>t.uriTemplate),['issue://{repo}/{number}','pr://{repo}/{number}','flight://{id}','job://{id}']);
});
