// Real personal-project Worker HTTP and store reset proof. No benchmark agent is invoked.
import {reset,start,sql} from './isolated_store.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
const output=process.argv[2]??'benchmark/verification/issue-58-cold-reset.json';
let server;
const stop=async()=>{if(server&&server.exitCode===null){const ended=new Promise(r=>server.once('exit',r));server.kill('SIGTERM');await ended;}server=null;};
try{
 const first=reset('readiness-proof-58',undefined,18758),c=JSON.parse(readFileSync(first.connection_file));server=await start(c);
 let session;
 const call=async(path,body)=>{const r=await fetch(c.origin+path,{method:body?'POST':'GET',headers:{authorization:`Bearer ${c.token}`,'content-type':'application/json',accept:'application/json, text/event-stream',...(session?{'mcp-session-id':session}:{})},body:body?JSON.stringify(body):undefined});return {status:r.status,body:await r.json()};};
 const head=execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
 const pub=await call('/v1/docs/publish',{body:readFileSync('AGENTS.md','utf8'),change_note:'isolated preflight, not benchmark',source:{repo:'ariaxhan/fleet-mcp',commit:head,path:'AGENTS.md'},source_observed_at:new Date().toISOString(),idempotency_key:crypto.randomUUID()});
 assert.equal(pub.status,201,JSON.stringify(pub));
 const listed=await call('/v1/docs/list');assert.equal(listed.status,200);assert.ok(JSON.stringify(listed.body).includes('AGENTS.md'));
 const initialized=await fetch(c.origin+'/mcp',{method:'POST',headers:{authorization:`Bearer ${c.token}`,'content-type':'application/json',accept:'application/json, text/event-stream'},body:JSON.stringify({jsonrpc:'2.0',id:0,method:'initialize',params:{protocolVersion:'2025-06-18',capabilities:{},clientInfo:{name:'freeze-input-preflight',version:'1'}}})});assert.equal(initialized.status,200);session=initialized.headers.get('mcp-session-id');
 const mcp=await call('/mcp',{jsonrpc:'2.0',id:1,method:'tools/list'});assert.equal(mcp.status,200,JSON.stringify(mcp));
 assert.deepEqual(mcp.body.result.tools.map(t=>t.name),c.tools);
 await stop();
 const dirty=sql(c.state,'SELECT COUNT(*) AS n FROM resources')[0].results[0].n;assert.ok(dirty>0);
 const second=reset('readiness-proof-58',undefined,18758),c2=JSON.parse(readFileSync(second.connection_file));server=await start(c2);
 const r=await fetch(c2.origin+'/v1/docs/list',{headers:{authorization:`Bearer ${c2.token}`}});const after=await r.json();assert.equal(r.status,200);assert.ok(!JSON.stringify(after).includes('AGENTS.md'));
 const init2=await fetch(c2.origin+'/mcp',{method:'POST',headers:{authorization:`Bearer ${c2.token}`,'content-type':'application/json',accept:'application/json, text/event-stream'},body:JSON.stringify({jsonrpc:'2.0',id:0,method:'initialize',params:{protocolVersion:'2025-06-18',capabilities:{},clientInfo:{name:'freeze-input-preflight',version:'1'}}})});assert.equal(init2.status,200);const session2=init2.headers.get('mcp-session-id');
 const templates=await fetch(c2.origin+'/mcp',{method:'POST',headers:{authorization:`Bearer ${c2.token}`,'content-type':'application/json',accept:'application/json, text/event-stream','mcp-session-id':session2},body:JSON.stringify({jsonrpc:'2.0',id:2,method:'resources/templates/list'})}).then(r=>r.json());
 mkdirSync('benchmark/verification',{recursive:true});
 writeFileSync(output,JSON.stringify({purpose:'real local personal Worker reset and surface preflight; no benchmark arm or pilot',at:new Date().toISOString(),pass:true,published_source:{repo:'ariaxhan/fleet-mcp',commit:head,path:'AGENTS.md'},dirty_resource_count:dirty,second_reset:second,tools:mcp.body.result.tools,resource_templates:templates.result.resourceTemplates,after_reset:after},null,2)+'\n');
 console.log(output);
}finally{await stop();}
