import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { issueGet, issueList, githubWebhook, reconcile, connector } from '../src/issues';
import { recallQuery, recallHealth, syncRecall, SOURCE_DB } from '../src/recall';
import { hmacHex } from '../src/auth';
const p=(s:string)=>new URLSearchParams(s);
const now=()=>new Date();
const caller={...connector,capabilities:['issue:read','recall:read','recall:health','recall:sync','admin']};
const fixture=(title:string)=>({number:13,title,body:'personal project',state:'open',labels:[],assignees:[],
 repository_url:'https://api.github.com/repos/ariaxhan/fleet-mcp',comments:0,updated_at:'2026-11-22T00:00:00Z'});

test('issue snapshots, signed invalidation, missed-webhook reconciliation and freshness failure',async()=>{
 const {env,db}=await setup(); env.GITHUB_WEBHOOK_SECRET='test-key';
 const original=globalThis.fetch; let title='original',offline=false,calls=0;
 globalThis.fetch=async(input:any,init:any)=>{
  assert.equal(init.redirect,'manual');
  calls++; assert.ok(String(input).startsWith('https://api.github.com/repos/ariaxhan/fleet-mcp/'));
  if(offline) throw new Error('offline');
  return Response.json(String(input).includes('issues?')?[fixture(title)]:fixture(title));
 };
 try {
  const first=await issueGet(env,caller,p('repo=ariaxhan/fleet-mcp&number=13'),now());
  assert.equal(first.body.title,'original'); assert.equal((first.body.meta as any).version,1);
  const before=calls;
  assert.equal((await issueGet(env,caller,p('repo=ariaxhan/fleet-mcp&number=13&since_version=1'),now())).body.unchanged,true);
  assert.equal(calls,before);
  await assert.rejects(issueGet(env,caller,p('repo=synthetic-excluded/repo&number=13'),now()),/source_not_allowlisted/);
  assert.equal(calls,before);
  title='webhook update';
  const raw=JSON.stringify({repository:{full_name:'ariaxhan/fleet-mcp'},issue:{number:13}});
  const headers={'x-github-event':'issues','x-hub-signature-256':'sha256='+await hmacHex('test-key',raw)};
  assert.equal((await githubWebhook(new Request('https://fixture/webhooks/github',{method:'POST',body:raw,headers}),env)).status,200);
  assert.equal((await issueGet(env,caller,p('repo=ariaxhan/fleet-mcp&number=13'),now())).body.title,title);
  title='missed webhook'; await reconcile(env,caller,'ariaxhan/fleet-mcp');
  assert.equal((await issueList(env,caller,p('repo=ariaxhan/fleet-mcp'),now())).body.coverage,'complete');
  assert.equal(db.prepare('SELECT count(*) n FROM issue_snapshots').get()!.n,3);
  assert.equal(db.prepare("SELECT count(*) n FROM change_events WHERE kind='issue'").get()!.n,3);
  offline=true; db.exec('UPDATE issue_heads SET invalidated=1');
  await assert.rejects(issueGet(env,caller,p('repo=ariaxhan/fleet-mcp&number=13'),now()));
  assert.equal(((await issueGet(env,caller,p('repo=ariaxhan/fleet-mcp&number=13&allow_stale=true'),now())).body.meta as any).cache_status,'stale');
  assert.equal((await githubWebhook(new Request('https://fixture',{method:'POST',body:raw}),env)).status,401);
 } finally {globalThis.fetch=original;db.close();}
});

test('owned recall collection, store report, rank, telemetry, removal and stale refusal',async()=>{
 const {env,db}=await setup();
 const data={source_repo:'ariaxhan/fleet-mcp',source_db:SOURCE_DB,observed_at:now().toISOString(),
  report:{schema_version:'test-v1',drift_flags:[],errors_last_write:null},
  lessons:[{id:'a',kind:'gotcha',what:'fleet-mcp freshness',why:'source observation',hit_count:0,last_recalled:null},
   {id:'b',kind:'pattern',what:'fleet-mcp snapshots',why:'history',hit_count:0,last_recalled:null}]};
 await syncRecall(env,caller,data,now());
 const r:any=await recallQuery(env,caller,p('query=freshness'),now());
 assert.equal(r.body.lessons[0].id,'a');assert.equal(r.body.lessons[0].hit_count,1);
 assert.ok(Number(r.body.latency_ms)>=0);
 let health:any=await recallHealth(env,caller,p(''),now());
 assert.equal(health.body.stores[0].learnings_count,2);assert.equal(health.body.stores[0].never_recalled_count,1);
 await assert.rejects(recallQuery(env,{...caller,sourceRepos:[]},p('query=freshness'),now()),/forbidden/);
 await assert.rejects(recallQuery(env,caller,p('query='),now()),/invalid_input/);
 await syncRecall(env,caller,{...data,observed_at:now().toISOString(),lessons:[data.lessons[1]]},now());
 assert.equal((await recallQuery(env,caller,p('query=freshness'),now())).body.total_matches,0);
 db.exec("UPDATE recall_collections SET observed_at='2000-01-01T00:00:00Z'");
 await assert.rejects(recallHealth(env,caller,p(''),now()),/freshness_unmet/);
 health=await recallHealth(env,caller,p('allow_stale=true'),now());
 assert.equal(health.body.meta.cache_status,'stale');assert.equal(health.body.stores[0].coverage_gaps.length,1);
 db.close();
});


test('a slower issue observation cannot replace a newer committed snapshot',async()=>{
 const {env,db}=await setup(); const original=globalThis.fetch;
 let release!:(value:Response)=>void,entered!:()=>void;
 const started=new Promise<void>(r=>entered=r);
 let count=0;
 globalThis.fetch=async()=>{
  if(++count===1) { entered(); return new Promise<Response>(r=>release=r); }
  return Response.json(fixture('newer observation'));
 };
 try {
  const older=issueGet(env,caller,p('repo=ariaxhan/fleet-mcp&number=13&consistency=validated'),now());
  const rejected=assert.rejects(older,/version_conflict|observation_conflict/);
  await started;
  await issueGet(env,caller,p('repo=ariaxhan/fleet-mcp&number=13&consistency=validated'),now());
  release(Response.json(fixture('older observation')));
  await rejected;
  assert.equal((await issueGet(env,caller,p('repo=ariaxhan/fleet-mcp&number=13'),now())).body.title,'newer observation');
  assert.equal(db.prepare('SELECT count(*) n FROM observation_guards').get()!.n,0);
 } finally {globalThis.fetch=original;db.close();}
});

test('older concurrent recall sync rolls back membership and freshness atomically',async()=>{
 const {env,db}=await setup();
 const original=env.DB.batch.bind(env.DB);
 let release!:()=>void,entered!:()=>void,first=true;
 const started=new Promise<void>(r=>entered=r),resume=new Promise<void>(r=>release=r);
 (env.DB as any).batch=async(list:any[])=>{
  if(first){first=false;entered();await resume;}
  return original(list);
 };
 const base={source_repo:'ariaxhan/fleet-mcp',source_db:SOURCE_DB,
  report:{schema_version:'test-v1',drift_flags:[]}};
 const lesson=(id:string)=>({id,kind:'gotcha',what:'fleet-mcp '+id,why:'concurrency',hit_count:0,last_recalled:null});
 const older=syncRecall(env,caller,{...base,observed_at:new Date(Date.now()-1000).toISOString(),lessons:[lesson('older')]},now());
 const rejected=assert.rejects(older,/observation_conflict/);
 await started;
 await syncRecall(env,caller,{...base,observed_at:now().toISOString(),lessons:[lesson('newer')]},now());
 release();await rejected;
 const result:any=await recallQuery(env,caller,p('query=fleet-mcp'),now());
 assert.deepEqual(result.body.lessons.map((x:any)=>x.id),['newer']);
 assert.equal(db.prepare('SELECT count(*) n FROM observation_guards').get()!.n,0);
 db.close();
});


test('repeated invalidation during an observation has a distinct commit fence',async()=>{
 const {env,db}=await setup(); const original=globalThis.fetch;
 globalThis.fetch=async()=>Response.json(fixture('prior snapshot'));
 let release!:(value:Response)=>void,entered!:()=>void;
 const started=new Promise<void>(r=>entered=r);
 try {
  await issueGet(env,caller,p('repo=ariaxhan/fleet-mcp&number=13'),now());
  db.exec('UPDATE issue_heads SET invalidated=1,invalidation_epoch=invalidation_epoch+1');
  globalThis.fetch=async()=>{entered();return new Promise<Response>(r=>release=r);};
  const pending=issueGet(env,caller,p('repo=ariaxhan/fleet-mcp&number=13'),now());
  const rejected=assert.rejects(pending,/freshness_unmet/);
  await started;
  db.exec('UPDATE issue_heads SET invalidated=1,invalidation_epoch=invalidation_epoch+1');
  release(Response.json(fixture('older pending response')));await rejected;
  assert.equal(db.prepare('SELECT invalidated FROM issue_heads').get()!.invalidated,1);
  assert.equal(db.prepare('SELECT count(*) n FROM issue_snapshots').get()!.n,1);
 } finally {globalThis.fetch=original;db.close();}
});

test('issue_list reconciles a 60-issue repo with one list call per page and no per-issue refetch',async()=>{
 const {env,db}=await setup(); const original=globalThis.fetch; let single=0,lists=0;
 const rows=Array.from({length:60},(_,i)=>({...fixture('t'+i),number:i+1}));
 globalThis.fetch=async(input:any)=>{
  const u=String(input);
  if(u.includes('issues?')){lists++;return Response.json(rows);}
  single++;return Response.json(rows[Number(u.split('/issues/')[1])-1]);
 };
 try {
  const out=await issueList(env,caller,p('repo=ariaxhan/fleet-mcp'),now());
  assert.equal((out.body.issues as any[]).length,60);
  assert.deepEqual(Object.keys((out.body.issues as any[])[0]).sort(),['labels','number','state','title','updated_at','version']);
  assert.equal(single,0); assert.equal(lists,1);
 } finally {globalThis.fetch=original;db.close();}
});
