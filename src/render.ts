import { resourceAllowed } from './allowlist-admin';
import puppeteer, { type Browser } from '@cloudflare/puppeteer';
import { record } from './ops';
import type { Caller } from './auth';
import { sha256Hex } from './auth';
import { canonical } from './cache';
import { CoreError, type Outcome } from './core';
import type { Env } from './handler';

// Bounded design decisions, not measured capacity, timeout, or price claims.
export const RENDER_LIMIT = 8, RENDER_IDLE_MS = 60_000, RENDER_TIMEOUT_MS = 30_000;
export const RENDER_PRINCIPAL_LIMIT = 4;          // Queued plus running jobs per principal.
export const RENDER_DAILY_LIMIT = 200;            // Enqueued renders per principal per UTC day.
export const RENDER_DAILY_BROWSER_MS = 1_800_000; // Browser time per principal per UTC day.
export const RENDER_POOL_MAX = 2;                 // Warm browsers per Durable Object, one per principal.
export const BROWSER_HOUR_USD = 0.09;             // Cost assumption for estimates, reconcile against Cloudflare billing.
export const RENDERER_VERSION = 'fleet-render-v1', NORMALIZATION_VERSION = 'norm-1', READINESS_RULE = 'fixture status equals ready';
const FIXTURE_URL = 'fixture://fleet-mcp/synthetic-html';
class RenderCancelled extends Error {}
const CLEANUP_RESERVE_MS = 5_000; // Design decision within the total deadline.
class RenderDeadline extends Error {}
function until<T>(end: number, action: ()=>Promise<T>, late?: (value:T)=>void): Promise<T> {
  if(Date.now()>=end) return Promise.reject(new RenderDeadline());
  return new Promise((resolve,reject)=>{
    let expired=false;
    const timer=setTimeout(()=>{expired=true;reject(new RenderDeadline());},Math.max(0,end-Date.now()));
    Promise.resolve().then(()=>{if(Date.now()>=end) throw new RenderDeadline();return action();}).then(value=>{
      clearTimeout(timer);if(expired) {late?.(value);return;} resolve(value);
    },error=>{clearTimeout(timer);if(!expired) reject(error);});
  });
}
// Late resource acquisition is abandoned safely. A close never blocks queue progress.
function abandon(resource: {close():Promise<void>}) {void Promise.resolve().then(()=>resource.close()).catch(()=>{});}
type Viewport = { width: number; height: number; device_scale_factor: number };
type StateProfile = { id: string; version: string; locale: string; theme: 'light'|'dark' };
type Input = { idempotency_key: string; delay_ms: number; marker: string; viewport: Viewport; state: StateProfile; full_page: boolean };
type Usage = { enqueued: number; complete: number; failed: number; cancelled: number; hits: number; browser_ms: number };
type Job = { id: string; caller: Caller; input: Input; state: 'queued'|'running'|'complete'|'failed'|'cancelled';
  ready?: boolean; render_identity?: Record<string,unknown>; render_identity_hash?: string; cache_status?: 'hit'|'miss';
  stored_render_id?: string; last_validated_at?: string; raw_screenshot_hash?: string; browser_ms?: number; est_cost_usd?: number;
  queued_at: string; started_at?: string; completed_at?: string; error?: string;
  session_id?: string; browser_version?: string; reused?: boolean; context_id?: string;
  context_closed?: boolean; initial_cookie_count?: number; screenshot_hash?: string; screenshot_bytes?: number };
type RenderEnv = Env & { RENDER_HUB: DurableObjectNamespace };
const scope = (c: Caller) => JSON.stringify([c.tenantId,c.namespaceId,c.principalId,c.tokenId]);
const name = (c: Caller) => JSON.stringify([c.tenantId,c.namespaceId]);
function permitted(c: Caller) {
  if(!c.capabilities.includes('verify:render') || !c.sourceRepos.includes('ariaxhan/fleet-mcp')) throw new CoreError(403,'forbidden');
}
const WIDTH_RANGE=[200,1280], HEIGHT_RANGE=[200,2000];
function inputOf(v: any): Input {
  const bad=()=>new CoreError(400,'invalid_input');
  if(!v || typeof v !== 'object' || Array.isArray(v) || Object.keys(v).some(k=>!['idempotency_key','delay_ms','marker','viewport','state','full_page'].includes(k))
    || !/^[\w.-]{8,128}$/.test(v.idempotency_key??'') || !Number.isInteger(v.delay_ms??0)
    || (v.delay_ms??0)<0 || (v.delay_ms??0)>20_000 || !/^[\w .:-]{1,80}$/.test(v.marker??'fleet-mcp fixture')
    || typeof (v.full_page??false)!=='boolean') throw bad();
  const vp=v.viewport??{}, st=v.state??{};
  if(typeof vp!=='object'||Array.isArray(vp)||typeof st!=='object'||Array.isArray(st)
    || Object.keys(vp).some(k=>!['width','height','device_scale_factor'].includes(k))
    || Object.keys(st).some(k=>!['id','version','locale','theme'].includes(k))) throw bad();
  const viewport={width:vp.width??390,height:vp.height??844,device_scale_factor:vp.device_scale_factor??1};
  if(!Number.isInteger(viewport.width)||viewport.width<WIDTH_RANGE[0]||viewport.width>WIDTH_RANGE[1]
    || !Number.isInteger(viewport.height)||viewport.height<HEIGHT_RANGE[0]||viewport.height>HEIGHT_RANGE[1]
    || ![1,2].includes(viewport.device_scale_factor)) throw bad();
  const state={id:st.id??'default',version:st.version??'1',locale:st.locale??'en-US',theme:st.theme??'light'};
  if(!/^[\w.-]{1,40}$/.test(state.id)||!/^[\w.-]{1,20}$/.test(state.version)||!/^[A-Za-z]{2}(-[A-Za-z]{2})?$/.test(state.locale)
    || !['light','dark'].includes(state.theme)) throw bad();
  return {idempotency_key:v.idempotency_key,delay_ms:v.delay_ms??0,marker:v.marker??'fleet-mcp fixture',viewport,state,full_page:v.full_page??false};
}
const principalKey=(c: Caller)=>JSON.stringify([c.tenantId,c.namespaceId,c.principalId]);
const today=(d=new Date())=>d.toISOString().slice(0,10);
const emptyUsage=():Usage=>({enqueued:0,complete:0,failed:0,cancelled:0,hits:0,browser_ms:0});
export const estimateCostUsd=(ms:number)=>Math.round(ms/3_600_000*BROWSER_HOUR_USD*1e6)/1e6;
export async function renderCall(env: RenderEnv,c: Caller,input: unknown): Promise<Outcome> {
  permitted(c); inputOf(input);
  if (!await resourceAllowed(env,c,'browser_profile','fleet-mcp-fixture')) throw new CoreError(403,'forbidden');
  const r=await env.RENDER_HUB.get(env.RENDER_HUB.idFromName(name(c))).fetch('https://render/enqueue',
    {method:'POST',body:JSON.stringify({caller:c,input})});
  const body=await r.json() as Record<string,unknown>;
  if(!r.ok) throw new CoreError(r.status,String(body.error));
  return {body,status:r.status};
}
function hubFor(env: RenderEnv,c: Caller) { return env.RENDER_HUB.get(env.RENDER_HUB.idFromName(name(c))); }
export async function renderCancel(env: RenderEnv,c: Caller,id: string): Promise<Outcome> {
  permitted(c);
  if(!/^[a-f0-9-]{36}$/.test(id)) throw new CoreError(400,'invalid_render_id');
  if (!await resourceAllowed(env,c,'resource',`render://${id}`)) throw new CoreError(404,'not_found');
  const r=await hubFor(env,c).fetch(`https://render/cancel/${id}`,{method:'POST',body:JSON.stringify({caller:c})});
  return {body:await r.json() as Record<string,unknown>,status:r.status};
}
export async function renderUsage(env: RenderEnv,c: Caller): Promise<Outcome> {
  permitted(c);
  const r=await hubFor(env,c).fetch('https://render/usage',{method:'POST',body:JSON.stringify({caller:c})});
  return {body:await r.json() as Record<string,unknown>,status:r.status};
}
export async function getRender(env: RenderEnv,c: Caller,id: string,screenshot=false): Promise<Response> {
  permitted(c);
  if (!await resourceAllowed(env,c,'resource',`render://${id}`)) throw new CoreError(404,'not_found');
  if(!/^[a-f0-9-]{36}$/.test(id)) throw new CoreError(400,'invalid_render_id');
  return env.RENDER_HUB.get(env.RENDER_HUB.idFromName(name(c))).fetch(`https://render/${screenshot?'screenshot':'jobs'}/${id}`,
    {method:'POST',body:JSON.stringify({caller:c})});
}

type PoolEntry = { browser: Browser; last: number };
/** Alarm owns execution after the initiating HTTP request returns. No waitUntil work queue. */
export class RenderHub {
  // Warm pool: one browser per principal, so no page, cookie or context ever crosses principals.
  private pool=new Map<string,PoolEntry>();
  private busy=false;
  private activeDeadline=0;
  private activeId?: string;
  private cancel?: ()=>void;
  constructor(private state: DurableObjectState,private env: Env,
    private launch: ()=>Promise<Browser> = ()=>puppeteer.launch(env.BROWSER,{keep_alive:RENDER_IDLE_MS}),
    private timing={totalMs:RENDER_TIMEOUT_MS,cleanupMs:CLEANUP_RESERVE_MS}) {}
  private async authorized(c: Caller) {
    permitted(c);
    if (!await resourceAllowed(this.env,c,'browser_profile','fleet-mcp-fixture')) throw new CoreError(403,'forbidden');
    const row=await this.env.DB.prepare(`SELECT t.*, n.policy_revision FROM tokens t JOIN namespaces n
      ON n.tenant_id=t.tenant_id AND n.namespace_id=t.namespace_id WHERE t.token_id=?`).bind(c.tokenId).first<any>();
    if(!row || row.revoked_at!==null || Date.parse(row.expires_at)<=Date.now() || row.policy_revision!==c.policyRevision
      || row.tenant_id!==c.tenantId || row.namespace_id!==c.namespaceId || row.principal_id!==c.principalId
      || !JSON.parse(row.capabilities).includes('verify:render') || !JSON.parse(row.source_repos).includes('ariaxhan/fleet-mcp'))
      throw new CoreError(403,'forbidden');
  }
  private usageKey(c: Caller,day=today()) { return `usage:${principalKey(c)}:${day}`; }
  private async addUsage(s: {get:any;put:any},c: Caller,patch: Partial<Usage>) {
    const key=this.usageKey(c), u:Usage={...emptyUsage(),...(await s.get(key)??{})};
    for(const [k,v] of Object.entries(patch)) (u as any)[k]+=v as number;
    await s.put(key,u);
  }
  private async closePool(key?: string) {
    const keys=key?[key]:[...this.pool.keys()];
    for(const k of keys) {
      const e=this.pool.get(k);this.pool.delete(k);
      if(e) {const closing=e.browser.close();void closing.catch(()=>{});try {await until(Date.now()+this.timing.cleanupMs,()=>closing);} catch {}}
    }
  }
  async fetch(r: Request): Promise<Response> {
    try {
      const {caller:c,input}=await r.json() as {caller:Caller;input:unknown};
      await this.authorized(c);
      const path=new URL(r.url).pathname;
      if(path==='/enqueue') {
        const parsed=inputOf(input), digest=await sha256Hex(JSON.stringify(parsed));
        const key=`key:${scope(c)}:${parsed.idempotency_key}`;
        const result=await this.state.storage.transaction(async s=>{
          const prior=await s.get<{id:string;digest:string}>(key);
          if(prior) {
            if(prior.digest!==digest) throw new CoreError(409,'idempotency_conflict');
            return {job:await s.get<Job>('job:'+prior.id),replayed:true};
          }
          const active=[...(await s.list<Job>({prefix:'job:'})).values()].filter(j=>['queued','running'].includes(j.state));
          if(active.length>=RENDER_LIMIT) throw new CoreError(429,'render_capacity');
          if(active.filter(j=>principalKey(j.caller)===principalKey(c)).length>=RENDER_PRINCIPAL_LIMIT) throw new CoreError(429,'render_principal_concurrency');
          const used:Usage={...emptyUsage(),...(await s.get<Usage>(this.usageKey(c))??{})};
          if(used.enqueued>=RENDER_DAILY_LIMIT || used.browser_ms>=RENDER_DAILY_BROWSER_MS) throw new CoreError(429,'render_quota_exceeded');
          const job:Job={id:crypto.randomUUID(),caller:c,input:parsed,state:'queued',queued_at:new Date().toISOString()};
          await s.put('job:'+job.id,job); await s.put(key,{id:job.id,digest});
          await this.addUsage(s,c,{enqueued:1});
          await s.setAlarm(Date.now()+1);
          return {job,replayed:false};
        });
        return Response.json({render_id:result.job!.id,state:result.job!.state,replayed:result.replayed},{status:202});
      }
      if(path==='/usage') return Response.json(await this.usageReport(c));
      const match=/^\/(jobs|screenshot|cancel)\/([a-f0-9-]{36})$/.exec(path);
      const job=match?await this.state.storage.get<Job>('job:'+match[2]):null;
      if(match![1]==='cancel') {
        if(!job || scope(job.caller)!==scope(c)) return Response.json({result:'not_found',error:'render_not_found'},{status:404});
        if(job.state==='cancelled') return Response.json({result:'cancelled',render_id:job.id});
        if(job.state==='complete'||job.state==='failed') return Response.json({result:'already_complete',render_id:job.id,state:job.state});
        if(job.state==='queued') {
          job.state='cancelled';job.error='cancelled_by_caller';job.completed_at=new Date().toISOString();
          await this.state.storage.put('job:'+job.id,job);await this.addUsage(this.state.storage,c,{cancelled:1});
        } else if(this.activeId===job.id) this.cancel?.();
        return Response.json({result:'cancelled',render_id:job.id});
      }
      if(!job || scope(job.caller)!==scope(c)) throw new CoreError(404,'render_not_found');
      if(match![1]==='screenshot') {
        if(job.state!=='complete') throw new CoreError(409,'render_not_complete');
        const obj=await this.env.BLOBS.get(`render/${name(c)}/${job.screenshot_hash}.png`);
        if(!obj) throw new CoreError(503,'render_artifact_missing');
        return new Response(await obj.arrayBuffer(),{headers:{'content-type':'image/png','cache-control':'no-store'}});
      }
      const {caller,...publicJob}=job;
      return Response.json({...publicJob,concurrency_limit:1,fixture:'fleet-mcp synthetic HTML',renderer:RENDERER_VERSION,
        ready:job.ready===true,viewport:job.input.viewport,
        readiness:{rule:READINESS_RULE,timeout_ms:RENDER_TIMEOUT_MS},full_page:job.input.full_page});
    } catch(e) { return Response.json({error:e instanceof CoreError?e.code:'internal_error'},{status:e instanceof CoreError?e.status:500}); }
  }
  private async usageReport(c: Caller) {
    const days=await this.state.storage.list<Usage>({prefix:`usage:${principalKey(c)}:`});
    const byDay=[...days].map(([k,u])=>({day:k.slice(k.lastIndexOf(':')+1),...u,est_cost_usd:estimateCostUsd(u.browser_ms)}));
    const day=today(), cur=byDay.find(d=>d.day===day)??{day,...emptyUsage(),est_cost_usd:0};
    const total=byDay.reduce((a,d)=>a+d.browser_ms,0);
    return {principal_id:c.principalId,today:cur,days:byDay,total_browser_ms:total,total_est_cost_usd:estimateCostUsd(total),
      quota:{active_limit:RENDER_PRINCIPAL_LIMIT,daily_renders:RENDER_DAILY_LIMIT,daily_browser_ms:RENDER_DAILY_BROWSER_MS,
        daily_renders_remaining:Math.max(0,RENDER_DAILY_LIMIT-cur.enqueued),daily_browser_ms_remaining:Math.max(0,RENDER_DAILY_BROWSER_MS-cur.browser_ms)},
      cost_basis:{browser_hour_usd:BROWSER_HOUR_USD,kind:'design assumption applied to measured browser milliseconds, not a billed amount'}};
  }
  async alarm() {
    if(this.busy) {await this.state.storage.setAlarm(Math.max(Date.now()+1,this.activeDeadline+1));return;}
    this.busy=true;
    try {
      const jobs=await this.state.storage.list<Job>({prefix:'job:'});
      // A persisted running job after object restart is lost evidence, never silently reconstructed.
      for(const job of jobs.values()) if(job.state==='running') {
        job.state='failed';job.error='interrupted_data_loss';await this.state.storage.put('job:'+job.id,job);
        await this.addUsage(this.state.storage,job.caller,{failed:1});
      }
      // Fair dispatch: the principal served least recently goes first, ties by queue order.
      const served=new Map<string,string>();
      for(const j of jobs.values()) if(j.started_at) { const k=principalKey(j.caller); if((served.get(k)??'')<j.started_at) served.set(k,j.started_at); }
      const job=[...jobs.values()].filter(j=>j.state==='queued').sort((a,b)=>
        (served.get(principalKey(a.caller))??'').localeCompare(served.get(principalKey(b.caller))??'')
        ||a.queued_at.localeCompare(b.queued_at)||a.id.localeCompare(b.id))[0];
      if(!job) {await this.closePool();return;}
      const pk=principalKey(job.caller);
      job.state='running';job.started_at=new Date().toISOString();
      await record(this.env,'render_queue','verify_render',(Date.parse(job.started_at)-Date.parse(job.queued_at))/1000);
      await this.state.storage.put('job:'+job.id,job);
      const totalEnd=Date.now()+this.timing.totalMs;
      this.activeDeadline=totalEnd;this.activeId=job.id;
      const cancelled=new Promise<never>((_,rej)=>{this.cancel=()=>rej(new RenderCancelled());});cancelled.catch(()=>{});
      const workEnd=totalEnd-this.timing.cleanupMs;
      const step=<T>(fn:()=>Promise<T>,late?:(value:T)=>void)=>{
        const p=until(workEnd,fn,late);p.catch(()=>{});return Promise.race([p,cancelled]);};
      // Watchdog survives process loss. An overlapping alarm re-arms this deadline.
      await this.state.storage.setAlarm(totalEnd+1);
      let context: Awaited<ReturnType<Browser['createBrowserContext']>>|undefined;
      let discard=false;
      try {
        await step(()=>this.authorized(job.caller));
        let entry=this.pool.get(pk);
        job.reused=!!entry?.browser.connected;
        if(!entry?.browser.connected) {
          if(entry) await this.closePool(pk);
          if(this.pool.size>=RENDER_POOL_MAX) {
            const lru=[...this.pool].sort((a,b)=>a[1].last-b[1].last)[0][0];await this.closePool(lru);
          }
          entry={browser:await step(this.launch,abandon),last:Date.now()};this.pool.set(pk,entry);
        }
        entry.last=Date.now();
        const browser=entry.browser;
        job.session_id=browser.sessionId();job.browser_version=await step(()=>browser.version());
        context=await step(()=>browser.createBrowserContext(),abandon);job.context_id=context.id;
        const isolated=context;
        job.initial_cookie_count=(await step(()=>isolated.cookies())).length;
        if(job.initial_cookie_count!==0) throw new Error('context_not_isolated');
        await step(()=>isolated.setCookie({name:'fleet-fixture',value:job.id,domain:'fixture.invalid'}));
        const page=await step(()=>isolated.newPage(),abandon);
        const vp=job.input.viewport;
        await step(()=>page.setViewport({width:vp.width,height:vp.height,deviceScaleFactor:vp.device_scale_factor}));
        await step(()=>page.setContent(`<!doctype html><html lang="${job.input.state.locale}" data-theme="${job.input.state.theme}"><title>Fleet MCP render</title><h1>${job.input.marker}</h1><div id="status">waiting</div>
          <script>setTimeout(()=>document.querySelector('#status').textContent='ready',${job.input.delay_ms})</script>`,{timeout:Math.max(1,workEnd-Date.now()),waitUntil:'load'}));
        job.ready=false;
        await step(()=>page.waitForFunction("document.querySelector('#status').textContent === 'ready'",{timeout:Math.max(1,Math.min(workEnd-Date.now(),RENDER_TIMEOUT_MS))}));
        job.ready=true;
        await step(()=>this.authorized(job.caller));
        // Raw PNG is kept as evidence. The hash is over the normalized PNG: animations, transitions and carets frozen.
        const raw=await step(()=>page.screenshot({type:'png',fullPage:job.input.full_page}));
        job.raw_screenshot_hash=await step(()=>sha256Hex(new Uint8Array(raw)));
        await step(()=>page.addStyleTag({content:'*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}'}));
        const bytes=await step(()=>page.screenshot({type:'png',fullPage:job.input.full_page}));
        job.screenshot_hash=await step(()=>sha256Hex(new Uint8Array(bytes)));job.screenshot_bytes=bytes.length;
        job.render_identity={requested_url:FIXTURE_URL,final_url:FIXTURE_URL,viewport:vp,
          state_profile:{id:job.input.state.id,version:job.input.state.version,locale:job.input.state.locale,theme:job.input.state.theme},
          renderer_version:RENDERER_VERSION,browser:job.browser_version,readiness:{rule:READINESS_RULE,timeout_ms:RENDER_TIMEOUT_MS},
          normalization_version:NORMALIZATION_VERSION,full_page:job.input.full_page};
        job.render_identity_hash=await sha256Hex(canonical(job.render_identity));
        await step(()=>this.authorized(job.caller));
        const base=`render/${name(job.caller)}`;
        await step(()=>this.env.BLOBS.put(`${base}/raw/${job.id}.png`,raw));
        const latest=await this.state.storage.get<{render_id:string;screenshot_hash:string}>(`latest:${pk}:${job.render_identity_hash}`);
        job.cache_status=latest?.screenshot_hash===job.screenshot_hash?'hit':'miss';
        if(job.cache_status==='miss') await step(()=>this.env.BLOBS.put(`${base}/${job.screenshot_hash}.png`,bytes));
        else job.stored_render_id=latest!.render_id;
        job.state='complete';
      } catch(e) {
        discard=e instanceof RenderDeadline||e instanceof RenderCancelled;
        job.state=e instanceof CoreError||e instanceof RenderCancelled?'cancelled':'failed';
        job.error=e instanceof RenderCancelled?'cancelled_by_caller':e instanceof CoreError?e.code:e instanceof RenderDeadline?'render_deadline_exceeded'
          :job.ready===false?'readiness_timeout':'render_failed';
      } finally {
        if(context) try {await until(totalEnd,()=>context!.close());job.context_closed=true;}
        catch(e) {job.context_closed=false;job.state='failed';job.error=e instanceof RenderDeadline?'render_deadline_exceeded':'context_cleanup_failed';discard=true;}
        if(discard) await this.closePool(pk);
        this.activeId=undefined;this.cancel=undefined;
      }
      if(job.state==='complete') try {await until(totalEnd,()=>this.authorized(job.caller));}
      catch(e) {job.state=e instanceof RenderDeadline?'failed':'cancelled';job.error=e instanceof RenderDeadline?'render_deadline_exceeded':'forbidden';}
      job.completed_at=new Date().toISOString();
      job.browser_ms=Date.parse(job.completed_at)-Date.parse(job.started_at);job.est_cost_usd=estimateCostUsd(job.browser_ms);
      // Only a completed, ready render is indexed. A cancelled or failed render is never cached as a result.
      if(job.state==='complete') {
        const key=`latest:${pk}:${job.render_identity_hash}`, prior=await this.state.storage.get<{render_id:string}>(key);
        job.last_validated_at=job.completed_at;
        if(job.cache_status==='hit') {
          const stored=await this.state.storage.get<Job>('job:'+job.stored_render_id);
          if(stored) {stored.last_validated_at=job.completed_at;await this.state.storage.put('job:'+stored.id,stored);}
          await this.state.storage.put(key,{render_id:job.stored_render_id,screenshot_hash:job.screenshot_hash});
        } else await this.state.storage.put(key,{render_id:job.id,screenshot_hash:job.screenshot_hash,prior:prior?.render_id});
      }
      await this.state.storage.put('job:'+job.id,job);
      await this.addUsage(this.state.storage,job.caller,{browser_ms:job.browser_ms,
        complete:job.state==='complete'?1:0,failed:job.state==='failed'?1:0,cancelled:job.state==='cancelled'?1:0,hits:job.cache_status==='hit'&&job.state==='complete'?1:0});
      await record(this.env,'render_browser_ms',principalKey(job.caller),job.browser_ms);
      const pending=await this.state.storage.list<Job>({prefix:'job:'});
      await this.state.storage.setAlarm(Date.now()+([...pending.values()].some(j=>j.state==='queued')?1:RENDER_IDLE_MS));
    } finally {this.busy=false;}
  }
}
