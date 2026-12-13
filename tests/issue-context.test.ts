import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { connector, issueList, issueGet, reconcile, issueChanges, githubWebhook } from '../src/issues';
import { hmacHex } from '../src/auth';
const repo='ariaxhan/fleet-mcp';
const fixture=(number:number)=>({number,title:'issue '+number,body:'personal',state:'open',labels:['ready'],assignees:[{login:'ariaxhan'}],
 repository_url:'https://api.github.com/repos/'+repo,comments:0,updated_at:new Date().toISOString()});
const params=(extra='')=>new URLSearchParams('repo='+repo+extra);
test('issue list filters and limits summaries; issue feed uses scoped cursor and field changes',async()=>{
 const {env,db,call,tokens}=await setup(),original=globalThis.fetch;
 let rows=[fixture(1),fixture(2)];
 globalThis.fetch=async(input:any)=>Response.json(String(input).includes('pulls?')?[]:String(input).includes('issues?')?rows:rows[0]);
 try {
  const list:any=await issueList(env,connector,params('&labels=ready&assignee=ariaxhan&limit=1'),new Date());
  assert.equal(list.body.total_count,2);assert.equal(list.body.issues.length,1);
  assert.equal((await issueList(env,connector,params('&labels=missing'),new Date())).body.total_count,0);
  const published=await call(tokens.publisher,'/v1/docs/publish',{body:'private doc',change_note:'test',idempotency_key:'private-doc-fixture',source:{repo,commit:'a'.repeat(40),path:'private-doc'},source_observed_at:new Date().toISOString()});
  assert.equal(published.status,201);
  const boot=await issueChanges(env,connector,params(),new Date());
  assert.ok(!JSON.stringify(boot.body).includes('private-doc'));
  assert.equal((boot.body.resources as any[]).length,2);
  rows=[{...rows[0],title:'changed'},rows[1]];
  await issueGet(env,connector,params('&number=1&consistency=validated'),new Date());
  const feed:any=await issueChanges(env,connector,params('&cursor='+encodeURIComponent(String(boot.body.next_cursor))),new Date());
  assert.equal(feed.body.events.length,1);assert.ok(feed.body.events[0].changed_fields.includes('title'));
  assert.equal(feed.body.coverage,'complete');
  await assert.rejects(issueChanges(env,{...connector,principalId:'other'},params('&cursor='+encodeURIComponent(String(boot.body.next_cursor))),new Date()),/invalid_cursor/);
 }finally{globalThis.fetch=original;db.close();}
});
test('reconciliation page cannot overwrite an observation committed after page request',async()=>{
 const {env,db}=await setup(),original=globalThis.fetch;
 let release!:(r:Response)=>void,entered!:()=>void;
 const started=new Promise<void>(r=>entered=r);
 globalThis.fetch=async(input:any)=>String(input).includes('issues?')?(entered(),new Promise<Response>(r=>release=r)):Response.json({...fixture(1),title:'new direct'});
 try{
  const sweep=reconcile(env,connector,repo);await started;
  await issueGet(env,connector,params('&number=1'),new Date());
  release(Response.json([{...fixture(1),title:'older page'}]));await sweep;
  assert.equal((await issueGet(env,connector,params('&number=1'),new Date())).body.title,'new direct');
 }finally{globalThis.fetch=original;db.close();}
});
test('check webhook with empty pull refs invalidates PR snapshots for repair',async()=>{
 const {env,db}=await setup();env.GITHUB_WEBHOOK_SECRET='test';
 db.exec("INSERT INTO pull_heads VALUES ('personal','personal-docs','ariaxhan/fleet-mcp',1,1,0,'2026-12-01',0)");
 const raw=JSON.stringify({repository:{full_name:repo},check_run:{pull_requests:[]}});
 const response=await githubWebhook(new Request('https://fixture/webhooks/github',{method:'POST',body:raw,headers:{'x-github-event':'check_run','x-hub-signature-256':'sha256='+await hmacHex('test',raw)}}),env);
 assert.equal(response.status,200);assert.equal(db.prepare('SELECT invalidated FROM pull_heads').get()!.invalidated,1);db.close();
});
test('a webhook fences a first observation even before any issue head exists',async()=>{
 const {env,db}=await setup(),original=globalThis.fetch;env.GITHUB_WEBHOOK_SECRET='test';
 let release!:(r:Response)=>void,entered!:()=>void,calls=0;
 const started=new Promise<void>(r=>entered=r);
 globalThis.fetch=async()=>{if(++calls===1){entered();return new Promise<Response>(r=>release=r);}throw Error('offline');};
 try{
  const pending=issueGet(env,connector,params('&number=1'),new Date());
  const rejected=assert.rejects(pending,/version_conflict|observation_conflict/);await started;
  const raw=JSON.stringify({repository:{full_name:repo},issue:{number:1}});
  const response=await githubWebhook(new Request('https://fixture/webhooks/github',{method:'POST',body:raw,headers:{'x-github-event':'issues','x-hub-signature-256':'sha256='+await hmacHex('test',raw)}}),env);
  assert.equal(response.status,503);release(Response.json(fixture(1)));await rejected;
  assert.equal(db.prepare('SELECT count(*) n FROM issue_heads').get()!.n,0);
 }finally{globalThis.fetch=original;db.close();}
});
test('check webhook fences a first PR observation with no head or PR refs',async()=>{
 const {pullGet}=await import('../src/pulls');
 const {env,db}=await setup(),original=globalThis.fetch;env.GITHUB_WEBHOOK_SECRET='test';
 let release!:(r:Response)=>void,entered!:()=>void;
 const started=new Promise<void>(r=>entered=r);
 globalThis.fetch=async(input:any)=>{
  const url=String(input);if(url.endsWith('/pulls/1')){entered();return new Promise<Response>(r=>release=r);}
  return Response.json(url.includes('check-runs')?{check_runs:[]}:[]);
 };
 try{
  const pending=pullGet(env,connector,params('&number=1'),new Date());
  const rejected=assert.rejects(pending,/observation_conflict/);await started;
  const raw=JSON.stringify({repository:{full_name:repo},check_run:{pull_requests:[]}});
  assert.equal((await githubWebhook(new Request('https://fixture/webhooks/github',{method:'POST',body:raw,headers:{'x-github-event':'check_run','x-hub-signature-256':'sha256='+await hmacHex('test',raw)}}),env)).status,200);
  release(Response.json({number:1,base:{repo:{full_name:repo},ref:'main'},head:{sha:'a'.repeat(40),ref:'feature'},changed_files:0,body:''}));
  await rejected;assert.equal(db.prepare('SELECT count(*) n FROM pull_heads').get()!.n,0);
 }finally{globalThis.fetch=original;db.close();}
});
test('reconciliation refetches a page invalidated before its per-issue observation starts',async()=>{
 const {env,db}=await setup(),original=globalThis.fetch;let single=0;
 globalThis.fetch=async(input:any)=>{
  if(String(input).includes('issues?')){
   db.exec("INSERT INTO issue_invalidation_epochs VALUES ('personal','personal-docs','ariaxhan/fleet-mcp',1,1)");
   return Response.json([{...fixture(1),title:'old page'}]);
  }
  single++;return Response.json({...fixture(1),title:'after invalidation'});
 };
 try{
  await reconcile(env,connector,repo);
  assert.equal(single,1);assert.equal((await issueGet(env,connector,params('&number=1'),new Date())).body.title,'after invalidation');
 }finally{globalThis.fetch=original;db.close();}
});
