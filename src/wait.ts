import type { Env } from './handler';
import type { Caller } from './auth';
import { CoreError, type Outcome } from './core';
import { connectors } from './connector';
import { sweepFleetJobs } from './jobs';
import { requireFleet, fleetScope, fleetHead, fleetCursor, flightRows, flightId, STATES, repos } from './fleet';

// Bounded observation limits are design decisions, not client timeout or capacity measurements.
export const WAIT_CAP_S=20, WAIT_TTL_MS=86400_000, MAX_ACTIVE=128;
export const JOB_STATES = ['queued', 'leased', 'done', 'failed', 'unsupported', 'refused', 'unavailable'];
type Condition = { flight_id: string; state: string } | { job_id: string; state: string } | { repo: string };
type Saved = { scope: string; condition: Condition; from: number; created: number; result?: any };
export const hubName = (c: {tenantId:string;namespaceId:string}) => JSON.stringify([c.tenantId,c.namespaceId]);
export async function fleetWait(env: Env,c: Caller,input: any, signal?: AbortSignal): Promise<Outcome> {
  requireFleet(c);
  if(!input || typeof input!=='object' || Array.isArray(input)) throw new CoreError(400,'invalid_input');
  const timeout=input?.timeout_s??WAIT_CAP_S;
  if(!Number.isFinite(timeout)||timeout<0||timeout>WAIT_CAP_S) throw new CoreError(400,'invalid_timeout');
  if(input.wait_id && input.condition) throw new CoreError(400,'invalid_input');
  if(input.wait_id && !/^[a-f0-9-]{36}$/.test(input.wait_id)) throw new CoreError(400,'invalid_wait_id');
  if(!input.wait_id) {
    const x=input.condition;
    if(!x || typeof x!=='object' || Array.isArray(x)
      || [x.flight_id,x.job_id,x.repo].filter(v=>v!==undefined).length!==1
      || !(typeof x.flight_id==='string' && x.flight_id.length>0 && x.flight_id.length<100 && STATES.includes(x.state)
        || typeof x.job_id==='string' && /^[a-f0-9-]{36}$/.test(x.job_id) && JOB_STATES.includes(x.state)
        || typeof x.repo==='string' && repos(c).includes(x.repo))) throw new CoreError(400,'invalid_condition');
  }
  const stub=env.FLEET_WAIT.get(env.FLEET_WAIT.idFromName(hubName(c)));
  const r=await stub.fetch('https://wait/call',{method:'POST',signal,body:JSON.stringify({caller:c,input:{...input,timeout_s:timeout}})});
  const body=await r.json() as Record<string,unknown>;
  if(!r.ok) throw new CoreError(r.status,String(body.error));
  return {body};
}

/** Persisted registration with event-driven wakeup. No state polling loop. */
export class WaitHub {
  private listeners=new Set<()=>void>();
  constructor(private storage: DurableObjectStorage,private env: Env) {}
  async fetch(request: Request): Promise<Response> {
    if(new URL(request.url).pathname==='/health') return Response.json({status:'ok'});
    if(new URL(request.url).pathname==='/notify') {
      for(const wake of [...this.listeners]) wake();
      return Response.json({notified:true});
    }
    try { return Response.json(await this.call(await request.json() as any, request.signal)); }
    catch(e) { return Response.json({error:e instanceof CoreError?e.code:'internal_error'},{status:e instanceof CoreError?e.status:500}); }
  }
  private async evaluate(saved: Saved,c: Caller) {
    await sweepFleetJobs(this.env,c,new Date(),false);
    let state=null;
    if ('job_id' in saved.condition) {
      const condition = saved.condition;
      const job = await this.env.DB.prepare(`SELECT j.* FROM connector_jobs j JOIN machines m ON m.machine_id=j.machine_id
        WHERE j.job_id=? AND j.tenant_id=? AND j.namespace_id=? AND m.tenant_id=j.tenant_id
          AND m.namespace_id=j.namespace_id AND m.revoked_at IS NULL`)
        .bind(condition.job_id,c.tenantId,c.namespaceId).first<any>();
      const repo=job && JSON.parse(job.params_json).repo;
      if (!job || (repo && !repos(c).includes(repo))) throw new CoreError(404,'not_found');
      if (saved.result) return saved.result;
      const event = await this.env.DB.prepare(`SELECT seq,job_status,source_observed_at FROM change_events
        WHERE tenant_id=? AND namespace_id=? AND kind='connector_job' AND name=? AND seq>? AND job_status=?
        ORDER BY seq LIMIT 1`).bind(c.tenantId,c.namespaceId,condition.job_id,saved.from,condition.state).first<any>();
      if (event || job.status===condition.state) {
        const latest = event ?? await this.env.DB.prepare(`SELECT seq FROM change_events WHERE tenant_id=? AND namespace_id=?
          AND kind='connector_job' AND name=? ORDER BY seq DESC LIMIT 1`).bind(c.tenantId,c.namespaceId,job.job_id).first<any>();
        state={job_id:job.job_id,status:event?.job_status??job.status,kind:job.kind,machine_id:job.machine_id,
          source_observed_at:event?.source_observed_at??job.source_observed_at,change_seq:latest?.seq??saved.from};
      }
    } else if('flight_id' in saved.condition) {
      const condition=saved.condition;
      const rows=await flightRows(this.env,c);
      if (saved.result && rows.some(r=>flightId(r)===condition.flight_id)) return saved.result;
      // Any matching post-registration transition counts even if a later state followed while disconnected.
      state=rows.find(r=>flightId(r)===condition.flight_id && r.event_kind===condition.state && r.change_seq>saved.from) ?? null;
      if(!state) {
        const latest=rows.find(r=>flightId(r)===condition.flight_id);
        if(latest?.event_kind===condition.state) state=latest;
      }
    } else {
      const condition=saved.condition;
      // Filter in SQL so unrelated visible events cannot starve a pattern behind a page.
      const row=await this.env.DB.prepare(`SELECT e.* FROM change_events e WHERE e.tenant_id=? AND e.namespace_id=? AND e.seq>?
        AND e.source_repo=? AND (
          (e.kind='fleet_event' AND EXISTS (SELECT 1 FROM fleet_events f JOIN machines m ON m.machine_id=f.machine_id
            WHERE f.change_seq=e.seq AND m.revoked_at IS NULL)) OR
          (e.kind='connector_job' AND EXISTS (SELECT 1 FROM connector_jobs j JOIN machines m ON m.machine_id=j.machine_id
            WHERE j.job_id=e.name AND m.revoked_at IS NULL))) ORDER BY e.seq LIMIT 1`)
        .bind(c.tenantId,c.namespaceId,saved.from,condition.repo).first<any>();
      state=row;
    }
    if(!state) return null;
    return {final_state:state,next_cursor:await fleetCursor(this.env,c,state.change_seq??state.seq)};
  }
  private async call({caller:c,input}: {caller:Caller;input:any}, signal?: AbortSignal) {
    requireFleet(c);
    const start=Date.now(),id=input.wait_id??crypto.randomUUID(),key='wait:'+id;
    let saved=await this.storage.get<Saved>(key);
    if(input.wait_id && !saved) throw new CoreError(404,'wait_not_found');
    if(saved && (saved.scope!==fleetScope(c))) throw new CoreError(404,'wait_not_found');
    if(saved && start-saved.created>WAIT_TTL_MS) { await this.storage.delete(key); throw new CoreError(410,'wait_expired'); }
    if(!saved) {
      if((await this.storage.list({prefix:'wait:',limit:1024})).size>=1024) throw new CoreError(429,'wait_capacity');
      saved={scope:fleetScope(c),condition:input.condition,from:await fleetHead(this.env,c),created:start};
      await this.storage.put(key,saved);
      await this.storage.setAlarm(start+WAIT_TTL_MS);
    }
    if(this.listeners.size>=MAX_ACTIVE) throw new CoreError(429,'wait_capacity');
    let cleanup=()=>{};
    try {
      let result:any=null;
      const deadline=start+input.timeout_s*1000;
      do {
        let wake:()=>void=()=>{};
        const event=new Promise<void>(resolve=>{wake=resolve;});
        this.listeners.add(wake);
        signal?.addEventListener('abort',wake,{once:true});
        let timer:ReturnType<typeof setTimeout>|undefined;
        cleanup=()=>{this.listeners.delete(wake); signal?.removeEventListener('abort',wake); if(timer) clearTimeout(timer);};
        result=await this.evaluate(saved,c);
        if(result || signal?.aborted || Date.now()>=deadline) { cleanup(); break; }
        await Promise.race([event,new Promise<void>(resolve=>{timer=setTimeout(resolve,Math.max(0,deadline-Date.now()));})]);
        cleanup();
      } while(!signal?.aborted && Date.now()<deadline);
      if(!result) result=await this.evaluate(saved,c);
      if(result) { saved.result=result; await this.storage.put(key,saved); }
      const connectorStatus=[...(await connectors(this.env,c,new Date())).values()].map(r=>({machine_id:r.machine_id,status:r.connector_status}));
      return {connector_status:connectorStatus,met:!!result,final_state:result?.final_state??null,waited_s:(Date.now()-start)/1000,wait_id:id,
        next_cursor:result?.next_cursor??await fleetCursor(this.env,c,saved.from)};
    } finally { cleanup(); }
  }
  async alarm() {
    const entries=await this.storage.list<Saved>({prefix:'wait:'});
    let next=Infinity;
    for(const [key,v] of entries) {
      if(v.created+WAIT_TTL_MS<=Date.now()) await this.storage.delete(key);
      else next=Math.min(next,v.created+WAIT_TTL_MS);
    }
    if(Number.isFinite(next)) await this.storage.setAlarm(next);
  }
}
