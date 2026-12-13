import type { Env } from './handler';
import type { Caller } from './auth';
import { sha256Hex } from './auth';
import { CoreError, PERSONAL_SOURCE_REPOS, type Outcome } from './core';
import { upstream } from './ops';

const scope = (c: Caller) => [c.tenantId, c.namespaceId];
function permitted(c: Caller, repo: string | null): string {
  if (!c.capabilities.includes('issue:read')) throw new CoreError(403, 'forbidden');
  if (!repo || !PERSONAL_SOURCE_REPOS.includes(repo) || !c.sourceRepos.includes(repo))
    throw new CoreError(403, 'source_not_allowlisted');
  return repo;
}
async function github(env: Env, repo:string, path: string): Promise<any> {
  const headers: Record<string,string> = { accept:'application/vnd.github+json',
    'user-agent':'fleet-mcp', 'x-github-api-version':'2022-11-28' };
  if (env.GITHUB_TOKEN) headers.authorization = `Bearer ${env.GITHUB_TOKEN}`;
  const r = await upstream(env,'github',()=>fetch(`https://api.github.com/repos/${repo}/${path}`,
    { headers, redirect:'manual', signal:AbortSignal.timeout(10000) }));
  if (!r.ok) throw new CoreError(r.status === 404 ? 404 : 503, r.status === 404 ? 'not_found' : 'github_unavailable');
  return r.json();
}
async function pages(env: Env, repo:string, path: string, key?: string): Promise<any[]> {
  const out:any[]=[];
  for (let page=1;page<=20;page++) {
    const result=await github(env,repo,`${path}${path.includes('?')?'&':'?'}per_page=100&page=${page}`);
    const rows=key ? result[key] : result;
    if (!Array.isArray(rows)) throw new CoreError(503,'github_invalid_response');
    out.push(...rows);
    if (rows.length<100) return out;
  }
  throw new CoreError(503,'github_pagination_incomplete');
}
const current = (env:Env,c:Caller,repo:string,number:number):Promise<any> => env.DB.prepare(`SELECT s.*, h.invalidated,
  h.invalidation_epoch,h.source_observed_at AS validated_at FROM pull_heads h JOIN pull_snapshots s
  ON s.tenant_id=h.tenant_id AND s.namespace_id=h.namespace_id AND s.repo=h.repo AND s.number=h.number
  AND s.version=h.version WHERE h.tenant_id=? AND h.namespace_id=? AND h.repo=? AND h.number=?`)
  .bind(...scope(c),repo,number).first();
function freshness(p:URLSearchParams) {
  const age=p.get('max_age_s')??'60',consistency=p.get('consistency')??'cached';
  if (!/^\d{1,9}$/.test(age) || !['cached','validated','strong'].includes(consistency)
    || ![null,'true','false'].includes(p.get('allow_stale'))) throw new CoreError(400,'invalid_input');
  return {age:Number(age),force:consistency!=='cached',stale:p.get('allow_stale')==='true'};
}
const meta=(row:any,status:string)=>({content_hash:row.content_hash,version:row.version,cache_status:status,
  source:'github+d1',served_at:new Date().toISOString(),source_observed_at:row.validated_at,
  last_validated_at:row.validated_at,computed_at:row.computed_at});
async function observe(env:Env,c:Caller,repo:string,number:number):Promise<any> {
  await env.DB.prepare('INSERT OR IGNORE INTO issue_invalidation_epochs VALUES (?,?,?,?,0)')
    .bind(...scope(c),repo,number).run();
  const old=await current(env,c,repo,number), observed=new Date().toISOString(),id=crypto.randomUUID();
  const epoch=await env.DB.prepare('SELECT SUM(epoch) AS epoch FROM issue_invalidation_epochs WHERE tenant_id=? AND namespace_id=? AND repo=? AND number IN (0,?)')
    .bind(...scope(c),repo,number).first<any>();
  const pr=await github(env,repo,`pulls/${number}`);
  if (pr.number!==number || pr.base?.repo?.full_name!==repo || !/^[a-f0-9]{40}$/.test(pr.head?.sha??''))
    throw new CoreError(503,'source_identity_mismatch');
  const [reviews,checks,files]=await Promise.all([pages(env,repo,`pulls/${number}/reviews`),
    pages(env,repo,`commits/${pr.head.sha}/check-runs`,'check_runs'), pages(env,repo,`pulls/${number}/files`)]);
  // GitHub caps changed-file enumeration. Refuse to claim a complete snapshot after truncation.
  if (Number(pr.changed_files)!==files.length) throw new CoreError(503,'github_files_incomplete');
  const latest=new Map<string,any>();
  for (const r of reviews) if(r.state!=='COMMENTED' && r.state!=='PENDING') latest.set(r.user?.login??String(r.id),r);
  const body=JSON.stringify({repo,number,title:pr.title,body:pr.body,state:pr.state,draft:pr.draft,
    url:pr.html_url,base:pr.base.ref,head:pr.head.ref,head_sha:pr.head.sha,merged:pr.merged,
    merge_state:pr.mergeable_state,github_updated_at:pr.updated_at,
    review_decisions:[...latest.values()].map(r=>({author:r.user?.login,state:r.state,submitted_at:r.submitted_at})),
    checks:checks.map(r=>({id:r.id,name:r.name,status:r.status,conclusion:r.conclusion,details_url:r.details_url})),
    changed_files:files.map(f=>({path:f.filename,previous_path:f.previous_filename,status:f.status,additions:f.additions,deletions:f.deletions})),
    linked_issues:[...new Set(Array.from((pr.body??'').matchAll(/\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#([1-9]\d*)/gi),
      (m:any)=>Number(m[1])))],linked_issues_coverage:'body_closing_references'});
  const hash=await sha256Hex(body),changed=old?.content_hash!==hash,version=(old?.version??0)+(changed?1:0);
  const guard=env.DB.prepare(`INSERT INTO observation_guards VALUES (?,?,?,COALESCE((SELECT version || ':' || source_observed_at || ':' || invalidation_epoch
    FROM pull_heads WHERE tenant_id=? AND namespace_id=? AND repo=? AND number=?),'absent') || ':' || COALESCE((SELECT SUM(epoch) AS epoch FROM issue_invalidation_epochs
    WHERE tenant_id=? AND namespace_id=? AND repo=? AND number IN (0,?)),0),?)`)
    .bind(...scope(c),id,...scope(c),repo,number,...scope(c),repo,number,(old?`${old.version}:${old.validated_at}:${old.invalidation_epoch}`:'absent')+':'+(epoch?.epoch??0));
  const statements=[guard];
  if(changed) statements.push(env.DB.prepare('INSERT INTO pull_snapshots VALUES (?,?,?,?,?,?,?,?,?)')
    .bind(...scope(c),repo,number,version,hash,body,observed,new Date().toISOString()),
    env.DB.prepare(`INSERT INTO change_events (tenant_id,namespace_id,kind,name,version,change_kind,source_repo,actor_principal_id,created_at)
      VALUES (?,?,'pr',?,?,?,?,?,?)`).bind(...scope(c),`${repo}/${number}`,version,old?'updated':'created',repo,c.principalId,new Date().toISOString()));
  statements.push(env.DB.prepare(`INSERT INTO pull_heads (tenant_id,namespace_id,repo,number,version,invalidated,source_observed_at)
    VALUES (?,?,?,?,?,0,?) ON CONFLICT DO UPDATE SET version=excluded.version,invalidated=0,source_observed_at=excluded.source_observed_at`)
    .bind(...scope(c),repo,number,version,observed),
    env.DB.prepare('DELETE FROM observation_guards WHERE tenant_id=? AND namespace_id=? AND id=?').bind(...scope(c),id));
  try {await env.DB.batch(statements);} catch {throw new CoreError(409,'observation_conflict');}
  return current(env,c,repo,number);
}
export async function pullGet(env:Env,c:Caller,p:URLSearchParams,now:Date):Promise<Outcome> {
  const repo=permitted(c,p.get('repo'));
  const raw=p.get('number');
  if(!raw || !/^[1-9]\d{0,8}$/.test(raw) || (p.has('since_version')&&!/^[1-9]\d{0,8}$/.test(p.get('since_version')!)))
    throw new CoreError(400,'invalid_input');
  const number=Number(raw),f=freshness(p); let row=await current(env,c,repo,number),status='hit';
  if(!row || row.invalidated || f.force || now.getTime()-Date.parse(row.validated_at)>f.age*1000) {
    try {row=await observe(env,c,repo,number);status='bypass';}
    catch(e) {if(!row || (e instanceof CoreError&&e.status===404))throw e;
      if(!f.stale)throw new CoreError(409,'freshness_unmet');status='stale';}
  }
  const body=JSON.parse(row.body),since=p.get('since_version');
  if(since===String(row.version)) return {body:{unchanged:true,meta:meta(row,status)}};
  if(since) {
    const prior=await env.DB.prepare('SELECT body FROM pull_snapshots WHERE tenant_id=? AND namespace_id=? AND repo=? AND number=? AND version=?')
      .bind(...scope(c),repo,number,Number(since)).first<any>();
    if(!prior)throw new CoreError(409,'version_unavailable');
    const old=JSON.parse(prior.body);
    return {body:{repo,number,from_version:Number(since),version:row.version,
      delta:Object.fromEntries(Object.entries(body).filter(([k,v])=>JSON.stringify(v)!==JSON.stringify(old[k]))),meta:meta(row,status)}};
  }
  return {body:{...body,version:row.version,content_hash:row.content_hash,meta:meta(row,status)},targetId:`${repo}/${number}`,digest:row.content_hash};
}
export async function invalidatePull(env:Env,c:Caller,repo:string,number?:number):Promise<void> {
  if (!c.capabilities.some(x=>['issue:read','issue:comment'].includes(x))) throw new CoreError(403,'forbidden');
  if (!PERSONAL_SOURCE_REPOS.includes(repo) || !c.sourceRepos.includes(repo)) throw new CoreError(403,'source_not_allowlisted');
  await env.DB.batch([env.DB.prepare('INSERT INTO issue_invalidation_epochs VALUES (?,?,?,?,1) ON CONFLICT DO UPDATE SET epoch=epoch+1')
    .bind(...scope(c),repo,number??0),env.DB.prepare(`UPDATE pull_heads SET invalidated=1,invalidation_epoch=invalidation_epoch+1
    WHERE tenant_id=? AND namespace_id=? AND repo=?${number===undefined?'':' AND number=?'}`)
    .bind(...scope(c),repo,...(number===undefined?[]:[number])),
    env.DB.prepare("UPDATE pull_coverage SET reconciled_at='1970-01-01T00:00:00Z' WHERE tenant_id=? AND namespace_id=? AND repo=?").bind(...scope(c),repo)]);
}
export async function reconcilePulls(env:Env,c:Caller,repo:string):Promise<any> {
  permitted(c,repo);const started=new Date().toISOString();
  // Reviews and checks need not advance PR updated_at. Sweep every PR to repair missed events.
  for(let page=1;page<=20;page++) {
    const rows=await github(env,repo,`pulls?state=all&sort=updated&direction=desc&per_page=100&page=${page}`);
    if(!Array.isArray(rows))throw new CoreError(503,'github_invalid_response');
    const selected=rows;
    for(let i=0;i<selected.length;i+=4) await Promise.all(selected.slice(i,i+4).map((r:any)=>observe(env,c,repo,r.number)));
    if(rows.length<100) {
      await env.DB.prepare('INSERT INTO pull_coverage VALUES (?,?,?,?,?) ON CONFLICT DO UPDATE SET covered_through=excluded.covered_through,reconciled_at=excluded.reconciled_at')
        .bind(...scope(c),repo,started,new Date().toISOString()).run();return {covered_through:started,coverage:'complete'};
    }
  }
  throw new CoreError(503,'reconciliation_incomplete');
}
export async function pullList(env:Env,c:Caller,p:URLSearchParams,now:Date):Promise<Outcome> {
  const repo=permitted(c,p.get('repo')),state=p.get('state')??'open',raw=p.get('limit')??'30',f=freshness(p);
  if(!['open','closed','all'].includes(state)||!/^\d{1,3}$/.test(raw)||Number(raw)<1||Number(raw)>100)
    throw new CoreError(400,'invalid_input');
  let coverage=await env.DB.prepare('SELECT * FROM pull_coverage WHERE tenant_id=? AND namespace_id=? AND repo=?').bind(...scope(c),repo).first<any>(),status='hit';
  if(!coverage||f.force||now.getTime()-Date.parse(coverage.reconciled_at)>f.age*1000) {
    try {coverage={...await reconcilePulls(env,c,repo),reconciled_at:new Date().toISOString()};status='bypass';}
    catch(e){if(!coverage||!f.stale)throw e;status='stale';}
  }
  const {results}=await env.DB.prepare(`SELECT s.body,s.version,h.invalidated FROM pull_heads h JOIN pull_snapshots s
    ON s.tenant_id=h.tenant_id AND s.namespace_id=h.namespace_id AND s.repo=h.repo AND s.number=h.number AND s.version=h.version
    WHERE h.tenant_id=? AND h.namespace_id=? AND h.repo=? ORDER BY h.number DESC`).bind(...scope(c),repo).all<any>();
  if(results.some(r=>r.invalidated)){if(!f.stale)throw new CoreError(409,'freshness_unmet');status='stale';}
  const pulls=results.map(r=>({...JSON.parse(r.body),version:r.version})).filter(r=>(state==='all'||r.state===state)
    &&(!p.has('head')||r.head===p.get('head'))&&(!p.has('base')||r.base===p.get('base')))
    .map(({number,title,state,head,base,head_sha,github_updated_at,version})=>({number,title,state,head,base,head_sha,github_updated_at,version}));
  const hash=await sha256Hex(JSON.stringify(pulls));
  return {body:{pulls:pulls.slice(0,Number(raw)),total_count:pulls.length,coverage:status==='stale'?'partial':'complete',covered_through:coverage.covered_through,
    meta:{content_hash:hash,version:hash,cache_status:status,source:'github+d1',served_at:new Date().toISOString(),
      source_observed_at:coverage.covered_through,last_validated_at:coverage.reconciled_at,computed_at:coverage.reconciled_at}}};
}
