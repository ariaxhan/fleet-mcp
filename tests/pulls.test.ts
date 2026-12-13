import {test} from 'node:test';
import assert from 'node:assert/strict';
import {setup} from './harness';
import {connector} from '../src/issues';
import {pullGet,pullList,invalidatePull,reconcilePulls} from '../src/pulls';
const p=(s='')=>new URLSearchParams('repo=ariaxhan/fleet-mcp&'+s);
const fixture=(title='real shape')=>({number:1,title,body:'Fixes #21',state:'open',draft:false,
 html_url:'https://github.com/ariaxhan/fleet-mcp/pull/1',head:{sha:'a'.repeat(40),ref:'feature'},
 base:{ref:'main',repo:{full_name:'ariaxhan/fleet-mcp'}},mergeable_state:'clean',merged:false,
 updated_at:'2026-12-12T00:00:00Z',changed_files:1});
test('durable PR snapshots include reviews checks files links and fail closed on stale observations',async()=>{
 const {env,db}=await setup();const original=globalThis.fetch;let title='first',calls=0,offline=false;
 globalThis.fetch=async(input:any)=>{calls++;if(offline)throw Error('offline');const u=String(input);
  assert.ok(u.startsWith('https://api.github.com/repos/ariaxhan/fleet-mcp/'));
  if(u.includes('/reviews?'))return Response.json([{id:1,user:{login:'reviewer'},state:'APPROVED'}]);
  if(u.includes('/check-runs?'))return Response.json({check_runs:[{id:1,name:'tests',status:'completed',conclusion:'success'}]});
  if(u.includes('/files?'))return Response.json([{filename:'src/test.ts',status:'modified',additions:2,deletions:1}]);
  if(u.includes('/pulls?'))return Response.json([fixture(title)]);
  return Response.json(fixture(title));};
 try {
  const first:any=await pullGet(env,connector,p('number=1'),new Date());
  assert.equal(first.body.review_decisions[0].state,'APPROVED');assert.deepEqual(first.body.linked_issues,[21]);
  assert.equal(first.body.checks[0].conclusion,'success');assert.equal(first.body.changed_files[0].path,'src/test.ts');
  const before=calls;assert.equal((await pullGet(env,connector,p('number=1&since_version=1'),new Date())).body.unchanged,true);assert.equal(calls,before);
  await assert.rejects(pullGet(env,connector,new URLSearchParams('repo=synthetic-excluded/repo&number=1'),new Date()),/source_not_allowlisted/);
  assert.equal(calls,before);
  title='webhook';await invalidatePull(env,connector,'ariaxhan/fleet-mcp',1);
  assert.equal((await pullGet(env,connector,p('number=1'),new Date())).body.title,title);
  const delta:any=await pullGet(env,connector,p('number=1&since_version=1'),new Date());assert.equal(delta.body.delta.title,title);
  title='missed';await reconcilePulls(env,connector,'ariaxhan/fleet-mcp');
  const listed:any=await pullList(env,connector,p('head=feature&base=main'),new Date());
  assert.equal(listed.body.pulls[0].title,title);assert.equal(listed.body.coverage,'complete');assert.equal(listed.body.pulls[0].body,undefined);
  assert.equal(db.prepare('SELECT count(*) n FROM pull_snapshots').get()!.n,3);
  await invalidatePull(env,connector,'ariaxhan/fleet-mcp',1);offline=true;
  await assert.rejects(pullGet(env,connector,p('number=1'),new Date()),/freshness_unmet/);
  assert.equal(((await pullGet(env,connector,p('number=1&allow_stale=true'),new Date())).body.meta as any).cache_status,'stale');
 }finally{globalThis.fetch=original;db.close();}
});
test('truncated PR file data is never committed as a complete snapshot',async()=>{
 const {env,db}=await setup();const original=globalThis.fetch;
 globalThis.fetch=async(input:any)=>{const u=String(input);
  if(u.includes('/reviews?')||u.includes('/files?'))return Response.json([]);
  if(u.includes('/check-runs?'))return Response.json({check_runs:[]});
  return Response.json(fixture());};
 try{await assert.rejects(pullGet(env,connector,p('number=1'),new Date()),/github_files_incomplete/);
  assert.equal(db.prepare('SELECT count(*) n FROM pull_snapshots').get()!.n,0);
 }finally{globalThis.fetch=original;db.close();}
});
test('PR invalidation fences an observation already in flight',async()=>{
 const {env,db}=await setup();const original=globalThis.fetch;
 let pause=false,release!:(r:Response)=>void,entered!:()=>void;
 const started=new Promise<void>(r=>entered=r);
 globalThis.fetch=async(input:any)=>{const u=String(input);
  if(u.includes('/reviews?'))return Response.json([]);
  if(u.includes('/files?'))return Response.json([{filename:'src/test.ts',additions:1,deletions:0}]);
  if(u.includes('/check-runs?'))return Response.json({check_runs:[]});
  if(pause){entered();return new Promise<Response>(r=>release=r);}
  return Response.json(fixture());};
 try{
  await pullGet(env,connector,p('number=1'),new Date());pause=true;
  const pending=pullGet(env,connector,p('number=1&consistency=validated'),new Date());
  const rejected=assert.rejects(pending,/freshness_unmet/);await started;
  await invalidatePull(env,connector,'ariaxhan/fleet-mcp',1);release(Response.json(fixture('stale response')));await rejected;
  assert.equal(db.prepare('SELECT invalidated FROM pull_heads').get()!.invalidated,1);
  assert.equal(db.prepare('SELECT count(*) n FROM pull_snapshots').get()!.n,1);
 }finally{globalThis.fetch=original;db.close();}
});
test('generic change feed conceals PR event metadata from callers without issue read',async()=>{
 const {db,call,tokens}=await setup();
 try{
  const reader=await call(tokens.reader,'/v1/changes'),agent=await call(tokens.agent,'/v1/changes');
  db.prepare(`INSERT INTO change_events (tenant_id,namespace_id,kind,name,version,change_kind,source_repo,actor_principal_id,created_at)
    VALUES ('personal','personal-docs','pr','ariaxhan/fleet-mcp/1',1,'created','ariaxhan/fleet-mcp','test','2026-12-12')`).run();
  const hidden=await call(tokens.reader,'/v1/changes?cursor='+encodeURIComponent(reader.body.next_cursor));
  const visible=await call(tokens.agent,'/v1/changes?cursor='+encodeURIComponent(agent.body.next_cursor));
  assert.deepEqual(hidden.body.events,[]);assert.equal(visible.body.events[0].kind,'pr');
 }finally{db.close();}
});
test('PR reads accept a second personal repo only when the caller allowlist permits it',async()=>{
 const {env,db}=await setup();const original=globalThis.fetch;let calls=0;
 globalThis.fetch=async(input:any)=>{calls++;const u=String(input);assert.ok(u.startsWith('https://api.github.com/repos/ariaxhan/nexus-office/'));
  if(u.includes('/reviews?'))return Response.json([]);
  if(u.includes('/files?'))return Response.json([{filename:'README.md',additions:1,deletions:0}]);
  if(u.includes('/check-runs?'))return Response.json({check_runs:[]});
  return Response.json({...fixture(),base:{ref:'main',repo:{full_name:'ariaxhan/nexus-office'}}});};
 const params=new URLSearchParams('repo=ariaxhan/nexus-office&number=1');
 try{
  await assert.rejects(pullGet(env,connector,params,new Date()),/source_not_allowlisted/);assert.equal(calls,0);
  const out=await pullGet(env,{...connector,sourceRepos:['ariaxhan/nexus-office']},params,new Date());
  assert.equal(out.body.repo,'ariaxhan/nexus-office');
 }finally{globalThis.fetch=original;db.close();}
});
