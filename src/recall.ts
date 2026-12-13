import { resourceAllowed } from './allowlist-admin';
import type { Env } from './handler';
import type { Caller } from './auth';
import { sha256Hex } from './auth';
import { CoreError, type Outcome } from './core';
import { copyGet, copyPut } from './cache';
import { connectors } from './connector';
import { sweepNamespace } from './jobs';
import { SOURCE_DB, REPO, KINDS, scope, bumpGeneration, evictRecallCache } from './recall-store';

export { SOURCE_DB };
function permit(c: Caller, cap: string) {
  if (!c.capabilities.includes(cap) || !c.sourceRepos.includes(REPO)) throw new CoreError(403,'forbidden');
}
const moderator = (c: Caller) => c.capabilities.includes('recall:moderate') && c.capabilities.includes('admin');
async function collection(env: Env,c: Caller,p: URLSearchParams,now: Date) {
  if (!await resourceAllowed(env,c,'source_db',SOURCE_DB) || !await resourceAllowed(env,c,'lesson_collection',SOURCE_DB)) throw new CoreError(404,'not_found');
  const row=await env.DB.prepare('SELECT * FROM recall_collections WHERE tenant_id=? AND namespace_id=? AND source_db=?')
    .bind(...scope(c),SOURCE_DB).first<any>();
  if (!row) throw new CoreError(503,'store_not_synced');
  const age=p.get('max_age_s') ?? '300'; // PRD 4.5 recall freshness default, design decision.
  if (!/^\d{1,9}$/.test(age) || ![null,'true','false'].includes(p.get('allow_stale')))
    throw new CoreError(400,'invalid_input');
  const stale=now.getTime()-Date.parse(row.observed_at)>Number(age)*1000;
  if (stale && p.get('allow_stale')!=='true') throw new CoreError(409,'freshness_unmet',{source_observed_at:row.observed_at});
  return {row,stale};
}
function metadata(row:any,stale:boolean,now:Date,cache:'hit'|'miss'='miss') {
  return {content_hash:row.content_hash,version:row.generation,corpus_generation:row.generation,cache_status:stale?'stale':cache==='hit'?'hit':'bypass',
    source:'studio-agentdb+d1',served_at:now.toISOString(),source_observed_at:row.observed_at,last_validated_at:row.observed_at,computed_at:row.observed_at};
}

// Ranking: BM25 (k1 1.2, b 0.75, standard defaults, design decisions) over a weighted document where the lesson
// "what" counts double the "why". A query term also matches a longer token it prefixes at half weight.
const K1=1.2,B=0.75,WHAT_W=2,WHY_W=1,PREFIX_W=0.5;
const tokens=(t:string)=>t.normalize('NFKC').toLowerCase().match(/[\p{L}\p{N}_-]+/gu)??[];
export function rankLessons(rows:any[],terms:string[]) {
  const docs=rows.map(x=>{
    const tf=new Map<string,number>(); let len=0;
    for (const [text,w] of [[x.what,WHAT_W],[x.why,WHY_W]] as [string,number][]) for (const tok of tokens(text)) {
      len+=w; tf.set(tok,(tf.get(tok)??0)+w);
    }
    return {x,tf,len};
  });
  const avg=docs.reduce((s,d)=>s+d.len,0)/(docs.length||1)||1;
  const freq=(d:{tf:Map<string,number>},t:string)=>{
    let f=0; for (const [tok,n] of d.tf) f+= tok===t ? n : t.length>=4 && tok.startsWith(t) ? n*PREFIX_W : 0;
    return f;
  };
  const df=terms.map(t=>docs.filter(d=>freq(d,t)>0).length);
  return docs.map(d=>({x:d.x,score:terms.reduce((s,t,i)=>{
    const f=freq(d,t); if(!f) return s;
    const idf=Math.log(1+(docs.length-df[i]+0.5)/(df[i]+0.5));
    return s+idf*f*(K1+1)/(f+K1*(1-B+B*d.len/avg));
  },0)})).filter(r=>r.score>0)
    .map(r=>({...r,score:Math.round(r.score*10000)/10000}))
    .sort((a,b)=>b.score-a.score||a.x.id.localeCompare(b.x.id));
}

const lessonOut=(x:any,score:number,now:string,viewer:boolean)=>({id:x.id,content_hash:x.content_hash,kind:x.kind,what:x.what,why:x.why,
  version:x.version,hit_count:x.hit_count+1,last_recalled:now,source_db:SOURCE_DB,score,
  moderation_status:x.moderation,...(x.moderation==='flagged'?{flagged:true}:{}),
  sync_status:x.sync_status,trust_label:'agent_written_untrusted_data',author:x.author??null,source:x.source??null,
  ...(viewer&&x.moderation_reason?{moderation_reason:x.moderation_reason}:{})});

export async function recallQuery(env:Env,c:Caller,p:URLSearchParams,now:Date):Promise<Outcome> {
  const start=performance.now();
  permit(c,'recall:read');
  const query=(p.get('query')??'').normalize('NFKC').trim().toLowerCase(), limit=Number(p.get('limit')??'8');
  const kinds=p.get('kinds')?.split(',')??KINDS;
  const incl=p.get('include_quarantined');
  if (!query || query.length>500 || !Number.isInteger(limit)||limit<1||limit>100 || !kinds.length||kinds.some(k=>!KINDS.includes(k))
    || ![null,'true','false'].includes(incl)) throw new CoreError(400,'invalid_input');
  // Only a moderator may see withheld text, and only on request.
  if (incl==='true' && !moderator(c)) throw new CoreError(403,'forbidden');
  const withheld=incl==='true';
  const {row,stale}=await collection(env,c,p,now);
  const terms=[...new Set(tokens(query))];
  if (!terms.length) throw new CoreError(400,'invalid_input');
  // The cache key embeds the corpus generation: a learn, moderation or sync moves the generation, so an old ranking cannot be served.
  const key=`${row.generation}/${await sha256Hex(JSON.stringify([terms,[...kinds].sort(),limit,withheld]))}`;
  let picked=await copyGet<{ids:{id:string;score:number}[];total:number}>(env,c,'recall_query',key,now);
  let hit=!!picked, rows:any[]=[];
  const hydrate=async(ids:string[])=>ids.length?(await env.DB.prepare(`SELECT * FROM recall_lessons WHERE tenant_id=? AND namespace_id=? AND source_db=?
    AND status='active' ${withheld?'':"AND moderation='active'"} AND id IN (${ids.map(()=>'?').join(',')})`).bind(...scope(c),SOURCE_DB,...ids).all<any>()).results:[];
  if (picked) {
    // Text always comes from D1 now, filtered by current moderation, so a cached ranking can never leak withheld text.
    rows=await hydrate(picked.ids.map(i=>i.id));
    if (rows.length!==picked.ids.length) { picked=null; hit=false; }
  }
  if (!picked) {
    const {results}=await env.DB.prepare(`SELECT * FROM recall_lessons WHERE tenant_id=? AND namespace_id=? AND source_db=? AND status='active'
      ${withheld?'':"AND moderation='active'"}`).bind(...scope(c),SOURCE_DB).all<any>();
    const ranked=rankLessons(results.filter(x=>kinds.includes(x.kind)),terms);
    picked={ids:ranked.slice(0,limit).map(r=>({id:r.x.id,score:r.score})),total:ranked.length};
    rows=ranked.slice(0,limit).map(r=>r.x);
    await copyPut(env,c,'recall_query',key,picked,now).catch(()=>{});
  }
  const byId=new Map(rows.map(x=>[x.id,x]));
  const selected=picked.ids.map(i=>({x:byId.get(i.id),score:i.score}));
  await env.DB.batch([
    ...selected.map(s=>env.DB.prepare(`UPDATE recall_lessons SET hit_count=hit_count+1,last_recalled=?
      WHERE tenant_id=? AND namespace_id=? AND source_db=? AND id=?`).bind(now.toISOString(),...scope(c),SOURCE_DB,s.x.id)),
    env.DB.prepare('INSERT INTO recall_queries VALUES (?, ?, ?, ?, ?, ?)')
      .bind(...scope(c),SOURCE_DB,await sha256Hex(query),picked.total,now.toISOString()),
  ]);
  return {body:{lessons:selected.map(s=>lessonOut(s.x,s.score,now.toISOString(),withheld)),total_matches:picked.total,
    latency_ms:performance.now()-start,latency_source:'Worker performance.now, query entry through telemetry commit',
    meta:metadata(row,stale,now,hit?'hit':'miss')}};
}

export async function recallHealth(env:Env,c:Caller,p:URLSearchParams,now:Date):Promise<Outcome> {
  permit(c,'recall:health');
  const {row,stale}=await collection(env,c,p,now);
  await sweepNamespace(env,c,now); // expired write-backs settle to failed before they are counted
  const stats=await env.DB.prepare(`SELECT coalesce(sum(moderation='active'),0) AS learnings_count,
    coalesce(sum(moderation='active' AND hit_count=0),0) AS never_recalled_count,
    coalesce(sum(moderation='flagged'),0) AS flagged_count, coalesce(sum(moderation='quarantined'),0) AS quarantined_count,
    coalesce(sum(sync_status='pending_sync'),0) AS pending_sync_count, coalesce(sum(sync_status='failed'),0) AS sync_failed_count
    FROM recall_lessons WHERE tenant_id=? AND namespace_id=? AND source_db=? AND status='active'`)
    .bind(...scope(c),SOURCE_DB).first<any>();
  const {results:gaps}=await env.DB.prepare(`SELECT query_hash,count(*) AS count FROM recall_queries
    WHERE tenant_id=? AND namespace_id=? AND source_db=? AND matches=0 AND observed_at>=?
    GROUP BY query_hash ORDER BY count DESC LIMIT 20`).bind(...scope(c),SOURCE_DB,new Date(now.getTime()-7*86400000).toISOString()).all();
  // Two different things, never merged: the schema report is a historical sync from Studio, the connector state is live.
  const live=[...(await connectors(env,c,now)).values()].map(m=>({machine_id:m.machine_id,connector_status:m.connector_status,
    last_heartbeat_at:m.last_heartbeat_at,outbox_depth:m.outbox_depth,last_reconciled_at:m.last_reconciled_at??null}));
  const order=['fresh','stale','offline'];
  return {body:{stores:[{source_db:SOURCE_DB,
    schema_report:{...JSON.parse(row.report),report_kind:'historical',source:'studio_sync',observed_at:row.observed_at},
    ...stats,never_recalled_rate:stats.learnings_count?stats.never_recalled_count/stats.learnings_count:null,
    corpus_generation:row.generation,
    coverage_gaps:gaps,coverage_gap_identity:'sha256 of normalized query',
    metric_source:'D1 recall_lessons and recall_queries; schema and error timestamp from read-only Studio sync'}],
    connector_health:{report_kind:'live',source:'sidecar_heartbeat',observed_at:now.toISOString(),
      status:live.length?order[Math.max(...live.map(m=>order.indexOf(m.connector_status)))]:'none',machines:live},
    meta:metadata(row,stale,now)}};
}

const ACTIONS:Record<string,{to:string;from:string[]}>={
  flag:{to:'flagged',from:['active']},quarantine:{to:'quarantined',from:['active','flagged']},release:{to:'active',from:['flagged','quarantined']}};
/** recall_quarantine: flag needs recall:flag, quarantine and release need recall:moderate plus admin. A flagged lesson is withheld at once. */
export async function recallQuarantine(env:Env,c:Caller,input:any,now:Date):Promise<Outcome> {
  if (!await resourceAllowed(env,c,'source_db',SOURCE_DB) || !await resourceAllowed(env,c,'lesson_collection',SOURCE_DB)) throw new CoreError(404,'not_found');
  const a=ACTIONS[input?.action as string];
  if (!a||!Object.hasOwn(ACTIONS,input.action)||typeof input.lesson_id!=='string'||!/^[\w.-]{1,128}$/.test(input.lesson_id)
    ||typeof input.reason!=='string'||!input.reason.trim()||input.reason.length>500||/[\u0000-\u0008\u000b-\u001f]/.test(input.reason)
    ||(input.idempotency_key!==undefined&&!(typeof input.idempotency_key==='string'&&/^[\w.:-]{1,128}$/.test(input.idempotency_key))))
    throw new CoreError(400,'invalid_input');
  if (input.action==='flag') permit(c,'recall:flag'); else { permit(c,'recall:moderate'); permit(c,'admin'); }
  const idem=input.idempotency_key??null, at=now.toISOString();
  const cur=await env.DB.prepare(`SELECT id,moderation,version FROM recall_lessons WHERE tenant_id=? AND namespace_id=? AND source_db=? AND id=? AND status='active'`)
    .bind(...scope(c),SOURCE_DB,input.lesson_id).first<any>();
  if (!cur) throw new CoreError(404,'not_found');
  if (idem) {
    const done=await env.DB.prepare('SELECT * FROM recall_moderation_log WHERE tenant_id=? AND namespace_id=? AND source_db=? AND idempotency_key=?')
      .bind(...scope(c),SOURCE_DB,idem).first<any>();
    if (done) {
      if (done.lesson_id!==input.lesson_id||done.action!==input.action) throw new CoreError(409,'idempotency_conflict');
      return {body:{lesson_id:done.lesson_id,status:done.to_state,version:done.version,idempotent_replay:true},targetId:done.lesson_id};
    }
  }
  if (!a.from.includes(cur.moderation)) throw new CoreError(409,'invalid_transition',{status:cur.moderation});
  const version=cur.version+1;
  try { await env.DB.batch([
    env.DB.prepare(`UPDATE recall_lessons SET moderation=?,moderation_reason=?,version=?,updated_at=?
      WHERE tenant_id=? AND namespace_id=? AND source_db=? AND id=? AND moderation=?`)
      .bind(a.to,input.reason,version,at,...scope(c),SOURCE_DB,cur.id,cur.moderation),
    env.DB.prepare(`INSERT INTO recall_moderation_log (tenant_id,namespace_id,source_db,lesson_id,action,from_state,to_state,reason,principal_id,idempotency_key,version,at)
      VALUES (?,?,?,?,?,?,?,?,?,?,?,?)`).bind(...scope(c),SOURCE_DB,cur.id,input.action,cur.moderation,a.to,input.reason,c.principalId,idem,version,at),
    bumpGeneration(env,c),
  ]); } catch { throw new CoreError(409,'moderation_conflict'); }
  await evictRecallCache(env,c);
  return {body:{lesson_id:cur.id,status:a.to,version,corpus_generation_bumped:true},targetId:cur.id};
}

export async function syncRecall(env:Env,c:Caller,input:any,now:Date):Promise<Outcome> {
  if (!await resourceAllowed(env,c,'source_db',SOURCE_DB)) throw new CoreError(403,'forbidden');
  permit(c,'recall:sync'); permit(c,'admin');
  if (input?.source_db!==SOURCE_DB||input.source_repo!==REPO||!Array.isArray(input.lessons)||input.lessons.length>1000
    ||!input.report||typeof input.report.schema_version!=='string'||!Array.isArray(input.report.drift_flags)
    ||Number.isNaN(Date.parse(input.observed_at))||Date.parse(input.observed_at)>now.getTime()) throw new CoreError(400,'invalid_input');
  const ids=new Set<string>();
  const lessons=[];
  for (const x of input.lessons) {
    if (typeof x.id!=='string'||!/^[\w.-]{1,128}$/.test(x.id)||ids.has(x.id)||!KINDS.includes(x.kind)
      ||typeof x.what!=='string'||!x.what||x.what.length>16000||typeof x.why!=='string'||x.why.length>16000
      ||!Number.isInteger(x.hit_count)||x.hit_count<0||!(x.last_recalled===null||typeof x.last_recalled==='string'))
      throw new CoreError(400,'invalid_input');
    ids.add(x.id);
    lessons.push({...x,content_hash:await sha256Hex(JSON.stringify([x.kind,x.what,x.why]))});
  }
  const hash=await sha256Hex(JSON.stringify({lessons,report:input.report}));
  const prior=await env.DB.prepare('SELECT * FROM recall_collections WHERE tenant_id=? AND namespace_id=? AND source_db=?')
    .bind(...scope(c),SOURCE_DB).first<any>();
  if(prior && Date.parse(prior.observed_at)>Date.parse(input.observed_at)) throw new CoreError(409,'observation_conflict');
  const generation=(prior?.generation??0)+(prior?.content_hash===hash?0:1);
  // Atomically replace membership. Telemetry survives refresh, deleted lessons stop serving.
  const guardId=crypto.randomUUID();
  const expected=prior ? `${prior.generation}:${prior.content_hash}:${prior.observed_at}` : 'absent';
  try { await env.DB.batch([
    env.DB.prepare(`INSERT INTO observation_guards VALUES (?, ?, ?,
      COALESCE((SELECT generation || ':' || content_hash || ':' || observed_at FROM recall_collections
        WHERE tenant_id=? AND namespace_id=? AND source_db=?),'absent'), ?)`)
      .bind(...scope(c),guardId,...scope(c),SOURCE_DB,expected),
    env.DB.prepare("UPDATE recall_lessons SET status='removed' WHERE tenant_id=? AND namespace_id=? AND source_db=? AND origin='sync'")
      .bind(...scope(c),SOURCE_DB),
    ...lessons.map(x=>env.DB.prepare(`INSERT INTO recall_lessons (tenant_id,namespace_id,source_db,id,content_hash,kind,what,why,hit_count,last_recalled,status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active')
      ON CONFLICT DO UPDATE SET content_hash=excluded.content_hash,kind=excluded.kind,what=excluded.what,why=excluded.why,
      hit_count=max(recall_lessons.hit_count,excluded.hit_count),last_recalled=coalesce(recall_lessons.last_recalled,excluded.last_recalled),status='active'`)
      .bind(...scope(c),SOURCE_DB,x.id,x.content_hash,x.kind,x.what,x.why,x.hit_count,x.last_recalled)),
    env.DB.prepare(`INSERT INTO recall_collections VALUES (?, ?, ?, ?, ?, ?, ?, ?)
      ON CONFLICT DO UPDATE SET generation=excluded.generation,content_hash=excluded.content_hash,observed_at=excluded.observed_at,report=excluded.report`)
      .bind(...scope(c),REPO,SOURCE_DB,generation,hash,input.observed_at,JSON.stringify(input.report)),
    // A D1-first lesson is superseded by its Studio twin (same content hash): the twin inherits moderation, the learn row retires.
    env.DB.prepare(`UPDATE recall_lessons SET moderation=(SELECT l.moderation FROM recall_lessons l WHERE l.tenant_id=recall_lessons.tenant_id AND l.namespace_id=recall_lessons.namespace_id
      AND l.source_db=recall_lessons.source_db AND l.origin='learn' AND l.status='active' AND l.content_hash=recall_lessons.content_hash AND l.moderation<>'active' LIMIT 1),
      moderation_reason=(SELECT l.moderation_reason FROM recall_lessons l WHERE l.tenant_id=recall_lessons.tenant_id AND l.namespace_id=recall_lessons.namespace_id
      AND l.source_db=recall_lessons.source_db AND l.origin='learn' AND l.status='active' AND l.content_hash=recall_lessons.content_hash AND l.moderation<>'active' LIMIT 1)
      WHERE tenant_id=? AND namespace_id=? AND source_db=? AND origin='sync' AND status='active' AND moderation='active' AND EXISTS
      (SELECT 1 FROM recall_lessons l WHERE l.tenant_id=recall_lessons.tenant_id AND l.namespace_id=recall_lessons.namespace_id AND l.source_db=recall_lessons.source_db
       AND l.origin='learn' AND l.status='active' AND l.content_hash=recall_lessons.content_hash AND l.moderation<>'active')`).bind(...scope(c),SOURCE_DB),
    env.DB.prepare(`UPDATE recall_lessons SET status='removed' WHERE tenant_id=? AND namespace_id=? AND source_db=? AND origin='learn' AND sync_status='ok' AND status='active'
      AND content_hash IN (SELECT content_hash FROM recall_lessons WHERE tenant_id=? AND namespace_id=? AND source_db=? AND origin='sync' AND status='active')`)
      .bind(...scope(c),SOURCE_DB,...scope(c),SOURCE_DB),
    env.DB.prepare('DELETE FROM observation_guards WHERE tenant_id=? AND namespace_id=? AND id=?').bind(...scope(c),guardId),
  ]); } catch { throw new CoreError(409,'observation_conflict'); }
  await evictRecallCache(env,c);
  return {body:{synced:lessons.length,generation,content_hash:hash,source_db:SOURCE_DB,source_observed_at:input.observed_at}};
}
