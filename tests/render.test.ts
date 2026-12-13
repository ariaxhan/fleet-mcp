import test from 'node:test';
import assert from 'node:assert/strict';
import type { Browser } from '@cloudflare/puppeteer';
import { RenderHub, RENDER_LIMIT, RENDER_PRINCIPAL_LIMIT, RENDER_DAILY_LIMIT } from '../src/render';
import { setup } from './harness';
import { authenticate } from '../src/auth';

async function fixture(fail=false,hang?:string) {
  const never=()=>new Promise<any>(()=>{});
  const timing=hang?{totalMs:60,cleanupMs:20}:undefined;
  const {env,db,tokens}=await setup();
  db.prepare("UPDATE tokens SET capabilities='[\"verify:render\"]' WHERE principal_id='publisher'").run();
  for(const who of ['agent','reader']) db.prepare(`UPDATE tokens SET capabilities='["verify:render"]' WHERE principal_id='${who}'`).run();
  const callers:Record<string,any>={};
  for(const who of ['publisher','agent','reader']) callers[who]=(await authenticate(new Request('https://fixture',{headers:{authorization:`Bearer ${tokens[who]}`}}),env,new Date()))!;
  const caller=callers.publisher;
  const data=new Map<string,any>();let alarm=0,launches=0,active=0,maxActive=0,closed=0;
  const storage:any={get:async(k:string)=>structuredClone(data.get(k)),put:async(k:string,v:any)=>{data.set(k,structuredClone(v));},
    list:async({prefix}:any)=>new Map([...data].filter(([k])=>k.startsWith(prefix)).map(([k,v])=>[k,structuredClone(v)])),
    setAlarm:async(n:number)=>{alarm=n;},transaction:async(fn:any)=>fn(storage)};
  const shot={bytes:[0]};let finish:()=>void=()=>{};
  const ready=new Promise<void>(r=>{finish=r;});
  if(hang==='r2') env.BLOBS.put=never;
  let browserCloses=0;
  const browser:any={connected:true,sessionId:()=> 'synthetic-session',version:async()=> 'synthetic-browser',close:async()=>{browserCloses++;browser.connected=false;if(hang==='browser-close') await never();},
    createBrowserContext:async()=>{
      if(hang==='context') return never();
      active++;maxActive=Math.max(active,maxActive);let cookies:any[]=[];
      return {id:crypto.randomUUID(),cookies:async()=>cookies,setCookie:async(c:any)=>{cookies.push(c);},
        close:async()=>{if(hang==='cleanup') await never();active--;closed++;},newPage:async()=>({setViewport:async()=>{},setContent:async()=>{},
          addStyleTag:async()=>{},waitForFunction:async()=>{await ready;if(fail) throw new Error('fixture timeout');},screenshot:async()=>['screenshot','browser-close'].includes(hang??'')?never():new Uint8Array([...shot.bytes,137,80,78,71])})};
    }};
  const hub=new RenderHub({storage} as DurableObjectState,env,async()=>{launches++;if(hang==='launch') return never();return browser as Browser;},timing);
  const callAs=async(who:string,path:string,input?:unknown)=>{
    const r=await hub.fetch(new Request('https://render'+path,{method:'POST',body:JSON.stringify({caller:callers[who],input})}));
    return {status:r.status,body:await r.json() as any};
  };
  const call=(path:string,input?:unknown)=>callAs('publisher',path,input);
  return {hub,call,callAs,shot,data,db,finish,browserCloses:()=>browserCloses,counts:()=>({launches,active,maxActive,closed,alarm})};
}

test('durable queued jobs complete after enqueue response, reuse browser, isolate and close contexts',async()=>{
  const f=await fixture();
  const a=await f.call('/enqueue',{idempotency_key:'render-first',delay_ms:2000});
  const b=await f.call('/enqueue',{idempotency_key:'render-second'});
  assert.equal(a.status,202);assert.equal((await f.call('/jobs/'+a.body.render_id)).body.state,'queued');
  assert.equal(f.counts().launches,0);
  const run=f.hub.alarm();await f.hub.alarm();f.finish();await run;await f.hub.alarm();
  const results=await Promise.all([a,b].map(x=>f.call('/jobs/'+x.body.render_id)));
  assert.deepEqual(results.map(x=>x.body.state),['complete','complete']);
  assert.deepEqual(results.map(x=>x.body.initial_cookie_count),[0,0]);
  assert.deepEqual(results.map(x=>x.body.context_closed),[true,true]);
  assert.notEqual(results[0].body.context_id,results[1].body.context_id);
  assert.equal(results[0].body.session_id,results[1].body.session_id);
  assert.equal(results.filter(x=>x.body.reused).length,1);
  assert.deepEqual({...f.counts(),alarm:0},{launches:1,active:0,maxActive:1,closed:2,alarm:0});
  assert.equal((await f.call('/enqueue',{idempotency_key:'render-first',delay_ms:2000})).body.replayed,true);
  assert.equal((await f.call('/enqueue',{idempotency_key:'render-first',delay_ms:1})).status,409);
});

test('capacity and fixture-only inputs are enforced, revocation cancels queued dispatch',async()=>{
  const f=await fixture();
  assert.equal((await f.call('/enqueue',{idempotency_key:'invalid-url',url:'https://excluded.invalid'})).status,400);
  const jobs: {status:number;body:any}[]=[];
  for(let i=0;i<RENDER_PRINCIPAL_LIMIT;i++) jobs.push(await f.call('/enqueue',{idempotency_key:`capacity-${i}`}));
  assert.equal((await f.call('/enqueue',{idempotency_key:'capacity-more'})).body.error,'render_principal_concurrency');
  f.db.prepare("UPDATE tokens SET revoked_at='2026-01-01' WHERE principal_id='publisher'").run();
  await f.hub.alarm();
  assert.equal(f.counts().launches,0);
  assert.equal(jobs.filter(j=>f.data.get('job:'+j.body.render_id).state==='cancelled').length,1);
});

test('render failure closes context and an interrupted run is recorded as data loss',async()=>{
  const f=await fixture(true);
  const a=await f.call('/enqueue',{idempotency_key:'render-failure'});
  f.finish();await f.hub.alarm();
  const result=await f.call('/jobs/'+a.body.render_id);
  assert.equal(result.body.state,'failed');assert.equal(result.body.context_closed,true);
  const job=f.data.get('job:'+a.body.render_id);job.state='running';f.data.set('job:'+job.id,job);
  await f.hub.alarm();
  assert.equal(f.data.get('job:'+job.id).error,'interrupted_data_loss');
});

for(const phase of ['launch','context','screenshot','r2','cleanup','browser-close']) {
  test(`total deadline bounds ${phase} and releases queue ownership`,{timeout:1000},async()=>{
    const f=await fixture(false,phase);
    const a=await f.call('/enqueue',{idempotency_key:'deadline-first'});
    f.finish();
    const alarm=f.hub.alarm();
    await f.hub.alarm();
    await alarm;
    const first=(await f.call('/jobs/'+a.body.render_id)).body;
    assert.equal(first.state,'failed');
    assert.ok(['render_deadline_exceeded','context_cleanup_failed','render_failed'].includes(first.error));
    assert.ok(first.completed_at);
    if(phase==='cleanup') assert.equal(first.context_closed,false);
    if(['context','screenshot','r2','cleanup','browser-close'].includes(phase)) assert.equal(f.browserCloses(),1);
    if(phase==='browser-close') assert.equal(first.error,'render_deadline_exceeded');
    const b=await f.call('/enqueue',{idempotency_key:'deadline-second'});
    await f.hub.alarm();
    assert.equal((await f.call('/jobs/'+b.body.render_id)).body.state,'failed');
  });
}

async function runAll(f:Awaited<ReturnType<typeof fixture>>) { f.finish(); for(let i=0;i<6;i++) await f.hub.alarm(); }

test('render identity, always-observe dedup by normalized screenshot hash, new render on changed page',async()=>{
  const f=await fixture();f.finish();
  const a=await f.call('/enqueue',{idempotency_key:'ident-aaaa'});await f.hub.alarm();
  const b=await f.call('/enqueue',{idempotency_key:'ident-bbbb'});await f.hub.alarm();
  f.shot.bytes=[7];
  const c=await f.call('/enqueue',{idempotency_key:'ident-cccc'});await f.hub.alarm();
  const d=await f.call('/enqueue',{idempotency_key:'ident-dddd',viewport:{width:500,height:800}});await f.hub.alarm();
  const [ja,jb,jc,jd]=await Promise.all([a,b,c,d].map(x=>f.call('/jobs/'+x.body.render_id).then(r=>r.body)));
  assert.equal(ja.cache_status,'miss');assert.equal(jb.cache_status,'hit');assert.equal(jb.stored_render_id,ja.id);
  assert.ok(ja.last_validated_at);assert.equal(ja.ready,true);
  assert.equal(jc.cache_status,'miss');assert.notEqual(jc.screenshot_hash,ja.screenshot_hash);
  assert.equal(ja.render_identity_hash,jc.render_identity_hash);
  assert.notEqual(jd.render_identity_hash,ja.render_identity_hash);
  assert.equal(jd.cache_status,'miss');
  assert.equal(ja.render_identity.browser,'synthetic-browser');assert.equal(ja.render_identity.normalization_version,'norm-1');
  assert.notEqual(ja.raw_screenshot_hash,undefined);
  assert.equal((await f.call('/enqueue',{idempotency_key:'ident-eeee',viewport:{width:5,height:800}})).status,400);
  assert.equal((await f.call('/enqueue',{idempotency_key:'ident-ffff',state:{theme:'neon'}})).status,400);
});

test('cancel: queued, running and terminal states, a cancelled render is never indexed',async()=>{
  const f=await fixture();
  const q=await f.call('/enqueue',{idempotency_key:'cancel-queued'});
  assert.deepEqual((await f.call('/cancel/'+q.body.render_id)).body.result,'cancelled');
  assert.equal((await f.call('/jobs/'+q.body.render_id)).body.state,'cancelled');
  assert.equal((await f.call('/cancel/'+q.body.render_id)).body.result,'cancelled');
  assert.equal((await f.call('/cancel/'+crypto.randomUUID())).status,404);
  const r=await f.call('/enqueue',{idempotency_key:'cancel-running'});
  const run=f.hub.alarm();await new Promise(x=>setTimeout(x,20));
  assert.equal((await f.call('/jobs/'+r.body.render_id)).body.state,'running');
  assert.equal((await f.call('/cancel/'+r.body.render_id)).body.result,'cancelled');
  await run;
  const j=(await f.call('/jobs/'+r.body.render_id)).body;
  assert.equal(j.state,'cancelled');assert.equal(j.error,'cancelled_by_caller');
  assert.equal([...f.data.keys()].filter(k=>k.startsWith('latest:')).length,0);
  const done=await f.call('/enqueue',{idempotency_key:'cancel-after'});f.finish();await f.hub.alarm();
  assert.equal((await f.call('/cancel/'+done.body.render_id)).body.result,'already_complete');
});

test('warm pool isolates principals: one browser per principal, LRU eviction at pool max, no cross-principal reads',async()=>{
  const f=await fixture();f.finish();
  const a=await f.callAs('publisher','/enqueue',{idempotency_key:'pool-aaaa1'});await f.hub.alarm();
  const b=await f.callAs('agent','/enqueue',{idempotency_key:'pool-bbbb1'});await f.hub.alarm();
  const a2=await f.callAs('publisher','/enqueue',{idempotency_key:'pool-aaaa2'});await f.hub.alarm();
  const get=(who:string,x:any)=>f.callAs(who,'/jobs/'+x.body.render_id).then(r=>r.body);
  assert.deepEqual([await get('publisher',a),await get('agent',b),await get('publisher',a2)].map(j=>j.reused),[false,false,true]);
  assert.equal(f.counts().launches,2);
  assert.equal((await f.callAs('agent','/jobs/'+a.body.render_id)).status,404);
  assert.equal((await f.callAs('agent','/cancel/'+a.body.render_id)).status,404);
  const c=await f.callAs('reader','/enqueue',{idempotency_key:'pool-cccc1'});await f.hub.alarm();
  assert.equal((await get('reader',c)).state,'complete');
  assert.ok(f.browserCloses()>=1);
  assert.equal((await f.callAs('agent','/usage')).body.today.enqueued,1);
  assert.equal((await f.callAs('publisher','/usage')).body.today.enqueued,2);
});

test('per-principal quota, usage report and cost accounting',async()=>{
  const f=await fixture();f.finish();
  const a=await f.call('/enqueue',{idempotency_key:'quota-aaaa'});await f.hub.alarm();
  const j=(await f.call('/jobs/'+a.body.render_id)).body;
  assert.equal(typeof j.browser_ms,'number');assert.equal(typeof j.est_cost_usd,'number');
  const u=(await f.call('/usage')).body;
  assert.equal(u.today.enqueued,1);assert.equal(u.today.complete,1);assert.equal(u.today.browser_ms,j.browser_ms);
  assert.equal(u.quota.daily_renders_remaining,RENDER_DAILY_LIMIT-1);assert.match(u.cost_basis.kind,/design assumption/);
  const day=new Date().toISOString().slice(0,10);
  const key=[...f.data.keys()].find(k=>k.startsWith('usage:'))!;assert.ok(key.endsWith(day));
  f.data.set(key,{...f.data.get(key),enqueued:RENDER_DAILY_LIMIT});
  assert.equal((await f.call('/enqueue',{idempotency_key:'quota-bbbb'})).body.error,'render_quota_exceeded');
  f.data.set(key,{...f.data.get(key),enqueued:1,browser_ms:1_800_000});
  assert.equal((await f.call('/enqueue',{idempotency_key:'quota-cccc'})).body.error,'render_quota_exceeded');
  const g=await f.call('/enqueue',{idempotency_key:'quota-dddd'}); assert.equal(g.status,429);
});
