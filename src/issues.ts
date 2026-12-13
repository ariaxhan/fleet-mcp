import type { Env } from './handler';
import type { Caller } from './auth';
import { constantTimeEqual, hmacHex, sha256Hex, writeAudit } from './auth';
import { CoreError, PERSONAL_SOURCE_REPOS, changes, type Outcome } from './core';
import { invalidatePull, pullGet, reconcilePulls } from './pulls';
import { upstream, record } from './ops';

// Design decisions: freshness 60 seconds, bounded reconciliation 20 pages.
const REPO = 'ariaxhan/fleet-mcp';
const RECONCILE_PARALLEL = 8;
export const connector: Caller = { tokenId: 'github-connector', principalId: 'github-connector',
  tenantId: 'personal', namespaceId: 'personal-docs', capabilities: ['issue:read'],
  sourceRepos: [REPO], policyRevision: 1 };
const scope = (c: Caller) => [c.tenantId, c.namespaceId];
function permitted(c: Caller, repo: string | null) {
  if (!c.capabilities.includes('issue:read')) throw new CoreError(403, 'forbidden');
  if (!repo || !PERSONAL_SOURCE_REPOS.includes(repo) || !c.sourceRepos.includes(repo))
    throw new CoreError(403, 'source_not_allowlisted');
  return repo;
}
async function github(env: Env, repo: string, path: string): Promise<any> {
  // Call sites construct paths from the fixed repo and validated integers only.
  const headers: Record<string, string> = { accept: 'application/vnd.github+json',
    'user-agent': 'fleet-mcp', 'x-github-api-version': '2022-11-28' };
  if (env.GITHUB_TOKEN) headers.authorization = `Bearer ${env.GITHUB_TOKEN}`;
  const r = await upstream(env, 'github', () => fetch(`https://api.github.com/repos/${repo}/${path}`, {
    headers, redirect: 'manual', signal: AbortSignal.timeout(10000) }));
  if (!r.ok) throw new CoreError(r.status === 404 ? 404 : 503, r.status === 404 ? 'not_found' : 'github_unavailable');
  return r.json();
}
async function current(env: Env, c: Caller, repo: string, number: number): Promise<any> {
  return env.DB.prepare(`SELECT s.*, h.invalidated, h.invalidation_epoch, h.source_observed_at AS validated_at FROM issue_heads h
    JOIN issue_snapshots s ON s.tenant_id=h.tenant_id AND s.namespace_id=h.namespace_id AND s.repo=h.repo
    AND s.number=h.number AND s.version=h.version WHERE h.tenant_id=? AND h.namespace_id=? AND h.repo=? AND h.number=?`)
    .bind(...scope(c), repo, number).first();
}
async function observe(env: Env, c: Caller, repo: string, number: number, prefetched?: any, pageStarted?: string, pageEpoch?: number): Promise<any> {
  // Read the commit identity before contacting the upstream. The transaction below
  // refuses publication if any observation or invalidation changed this identity.
  await env.DB.prepare('INSERT OR IGNORE INTO issue_invalidation_epochs VALUES (?,?,?,?,0)')
    .bind(...scope(c),repo,number).run();
  const old = await current(env,c,repo,number);
  const epoch=await env.DB.prepare('SELECT SUM(epoch) AS epoch FROM issue_invalidation_epochs WHERE tenant_id=? AND namespace_id=? AND repo=? AND number IN (0,?)')
    .bind(...scope(c),repo,number).first<any>();
  if(prefetched) {
    const total=await env.DB.prepare('SELECT COALESCE(SUM(epoch),0) AS epoch FROM issue_invalidation_epochs WHERE tenant_id=? AND namespace_id=? AND repo=?')
      .bind(...scope(c),repo).first<any>();
    if(total.epoch!==pageEpoch) prefetched=undefined;
  }
  const guardId=crypto.randomUUID();
  const expected=(old ? `${old.version}:${old.validated_at}:${old.invalidation_epoch}` : 'absent')+':'+(epoch?.epoch??0);
  const guard=()=>env.DB.prepare(`INSERT INTO observation_guards VALUES (?, ?, ?,
    COALESCE((SELECT version || ':' || source_observed_at || ':' || invalidation_epoch FROM issue_heads
      WHERE tenant_id=? AND namespace_id=? AND repo=? AND number=?),'absent') || ':' ||
    COALESCE((SELECT SUM(epoch) AS epoch FROM issue_invalidation_epochs WHERE tenant_id=? AND namespace_id=? AND repo=? AND number IN (0,?)),0), ?)`)
    .bind(...scope(c),guardId,...scope(c),repo,number,...scope(c),repo,number,expected);
  const clear=()=>env.DB.prepare('DELETE FROM observation_guards WHERE tenant_id=? AND namespace_id=? AND id=?')
    .bind(...scope(c),guardId);
  const observed = pageStarted ?? new Date().toISOString();
  if (pageStarted && old && old.validated_at >= pageStarted) return old;
  // A reconcile page already carries the issue object, so reuse it instead of refetching.
  const issue = prefetched ?? await github(env, repo, `issues/${number}`);
  if (issue.number !== number || issue.repository_url !== `https://api.github.com/repos/${repo}`)
    throw new CoreError(503, 'source_identity_mismatch');
  const count = Number(issue.comments), lastPage = Math.max(1, Math.ceil(count / 100));
  let comments: any[] = count ? await github(env, repo, `issues/${number}/comments?per_page=100&page=${lastPage}`) : [];
  if (lastPage > 1 && comments.length < 8)
    comments = [...await github(env, repo, `issues/${number}/comments?per_page=100&page=${lastPage - 1}`), ...comments];
  const body = JSON.stringify({ repo: repo, number, title: issue.title, body: issue.body, state: issue.state,
    labels: issue.labels.map((x: any) => typeof x === 'string' ? x : x.name),
    assignees: issue.assignees.map((x: any) => x.login), github_updated_at: issue.updated_at,
    linked_prs: issue.pull_request ? [issue.pull_request.html_url] : [],
    linked_prs_coverage: 'issue_pull_request_field_only',
    comments: comments.slice(-8).map((x: any) => ({ id: x.id, body: x.body, author: x.user?.login,
      created_at: x.created_at, updated_at: x.updated_at })) });
  const hash = await sha256Hex(body);
  if (old?.content_hash === hash) {
    try { await env.DB.batch([guard(),env.DB.prepare(`UPDATE issue_heads SET invalidated=0, source_observed_at=?
      WHERE tenant_id=? AND namespace_id=? AND repo=? AND number=? AND version=?`)
      .bind(observed, ...scope(c), repo, number, old.version),clear()]);
    } catch { throw new CoreError(409,'observation_conflict'); }
  } else {
    const version = (old?.version ?? 0) + 1, at = new Date().toISOString();
    try {
      await env.DB.batch([guard(),
        env.DB.prepare('INSERT INTO issue_snapshots VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)')
          .bind(...scope(c), repo, number, version, hash, body, observed, at),
        env.DB.prepare(`INSERT INTO issue_heads (tenant_id,namespace_id,repo,number,version,invalidated,source_observed_at) VALUES (?, ?, ?, ?, ?, 0, ?)
          ON CONFLICT DO UPDATE SET version=excluded.version, invalidated=0, source_observed_at=excluded.source_observed_at`)
          .bind(...scope(c), repo, number, version, observed),
        env.DB.prepare(`INSERT INTO change_events (tenant_id,namespace_id,kind,name,version,change_kind,source_repo,actor_principal_id,created_at)
          VALUES (?,?,'issue',?,?, ?,?,?,?)`).bind(...scope(c), `${repo}/${number}`, version,
          old ? 'updated' : 'created', repo, c.principalId, at),clear(),
      ]);
    } catch { throw new CoreError(409, 'version_conflict'); }
  }
  return current(env, c, repo, number);
}
function freshness(p: URLSearchParams) {
  const raw = p.get('max_age_s') ?? '60', consistency = p.get('consistency') ?? 'cached';
  if (!/^\d{1,9}$/.test(raw) || !['cached','validated','strong'].includes(consistency)
    || ![null,'true','false'].includes(p.get('allow_stale'))) throw new CoreError(400, 'invalid_input');
  return { maxAge: Number(raw), force: consistency !== 'cached', stale: p.get('allow_stale') === 'true' };
}
const meta = (row: any, status: string) => ({ content_hash: row.content_hash, version: row.version,
  cache_status: status, served_at: new Date().toISOString(), source_observed_at: row.validated_at,
  last_validated_at: row.validated_at, computed_at: row.computed_at, source: 'github+d1' });
export async function issueGet(env: Env, c: Caller, p: URLSearchParams, now: Date): Promise<Outcome> {
  const repo = permitted(c, p.get('repo')), raw = p.get('number');
  if (!raw || !/^[1-9]\d{0,8}$/.test(raw) || ![null,'true','false'].includes(p.get('include_comments'))
    || (p.has('since_version') && !/^[1-9]\d{0,8}$/.test(p.get('since_version')!))) throw new CoreError(400, 'invalid_input');
  const number = Number(raw), f = freshness(p);
  let row = await current(env, c, repo, number), status = 'hit';
  const expired = !row || row.invalidated || now.getTime() - Date.parse(row.validated_at) > f.maxAge * 1000;
  if (expired || f.force) {
    try { row = await observe(env, c, repo, number); status = 'bypass'; }
    catch (e) {
      console.error('issue_observation_failed',e instanceof Error ? e.message : 'unknown');
      if (!row || (e instanceof CoreError && e.status === 404)) throw e;
      if (!f.stale) throw new CoreError(409,'freshness_unmet',{source_observed_at:row.validated_at});
      status = 'stale';
    }
  }
  const body = JSON.parse(row.body);
  if(p.has('since_version') && p.get('since_version') !== String(row.version)) {
    const prior=await env.DB.prepare(`SELECT body FROM issue_snapshots WHERE tenant_id=? AND namespace_id=? AND repo=? AND number=? AND version=?`)
      .bind(...scope(c),repo,number,Number(p.get('since_version'))).first<any>();
    if(!prior) throw new CoreError(409,'version_unavailable');
    const old=JSON.parse(prior.body);
    const delta=Object.fromEntries(Object.entries(body).filter(([key,value])=>
      (key!=='comments'||p.get('include_comments')!=='false') && JSON.stringify(value)!==JSON.stringify(old[key])));
    return {body:{repo,number,from_version:Number(p.get('since_version')),version:row.version,delta,meta:meta(row,status)}};
  }
  if (p.get('include_comments') === 'false') delete body.comments;
  return { body: p.get('since_version') === String(row.version)
    ? { unchanged: true, meta: meta(row, status) }
    : { ...body, version: row.version, content_hash: row.content_hash, meta: meta(row, status) },
    targetId: `${repo}/${number}`, digest: row.content_hash };
}

export async function reconcile(env: Env, c: Caller, repo: string, full = false): Promise<any> {
  permitted(c, repo);
  const started = new Date().toISOString();
  const prior = await env.DB.prepare('SELECT * FROM issue_coverage WHERE tenant_id=? AND namespace_id=? AND repo=?')
    .bind(...scope(c), repo).first<any>();
  // Inclusive overlap protects same-second updates. Never advance on partial fetch.
  const since = !full && prior ? `&since=${encodeURIComponent(new Date(Date.parse(prior.covered_through) - 1000).toISOString())}` : '';
  for (let page = 1; page <= 20; page++) {
    const pageEpoch=await env.DB.prepare('SELECT COALESCE(SUM(epoch),0) AS epoch FROM issue_invalidation_epochs WHERE tenant_id=? AND namespace_id=? AND repo=?')
      .bind(...scope(c),repo).first<any>();
    const pageStarted = new Date().toISOString();
    const rows = await github(env, repo, `issues?state=all&sort=updated&direction=asc&per_page=100&page=${page}${since}`);
    // Bounded parallelism (design decision): sequential observation of the whole repo exceeded the
    // 15 s tool deadline once the repo passed ~50 issues (issue_list deadline_exceeded, 2026-12-12).
    for (let i = 0; i < rows.length; i += RECONCILE_PARALLEL)
      await Promise.all(rows.slice(i, i + RECONCILE_PARALLEL).map((issue: any) => observe(env, c, repo, issue.number, issue, pageStarted, pageEpoch.epoch)));
    if (rows.length < 100) {
      await env.DB.prepare(`INSERT INTO issue_coverage VALUES (?, ?, ?, ?, ?)
        ON CONFLICT DO UPDATE SET covered_through=excluded.covered_through, reconciled_at=excluded.reconciled_at`)
        .bind(...scope(c), repo, started, new Date().toISOString()).run();
      return { covered_through: started, coverage: 'complete' };
    }
  }
  throw new CoreError(503, 'reconciliation_incomplete');
}
export async function issueList(env: Env, c: Caller, p: URLSearchParams, now: Date): Promise<Outcome> {
  const repo = permitted(c, p.get('repo')), state = p.get('state') ?? 'open', f = freshness(p);
  if (!['open','closed','all'].includes(state)) throw new CoreError(400, 'invalid_input');
  let coverage = await env.DB.prepare('SELECT * FROM issue_coverage WHERE tenant_id=? AND namespace_id=? AND repo=?')
    .bind(...scope(c), repo).first<any>();
  let status = 'hit';
  if (!coverage || f.force || now.getTime() - Date.parse(coverage.reconciled_at) > f.maxAge * 1000) {
    try { coverage = { ...await reconcile(env,c,repo,!coverage || f.force), reconciled_at: new Date().toISOString() }; status = 'bypass'; }
    catch (e) { if (!coverage || !f.stale) throw e; status = 'stale'; }
  }
  const { results } = await env.DB.prepare(`SELECT s.*, h.invalidated, h.invalidation_epoch, h.source_observed_at AS validated_at FROM issue_heads h
    JOIN issue_snapshots s ON s.tenant_id=h.tenant_id AND s.namespace_id=h.namespace_id AND s.repo=h.repo
    AND s.number=h.number AND s.version=h.version WHERE h.tenant_id=? AND h.namespace_id=? AND h.repo=? ORDER BY h.number`)
    .bind(...scope(c), repo).all<any>();
  if (results.some(r => r.invalidated)) {
    if (!f.stale) throw new CoreError(409,'freshness_unmet');
    status = 'stale';
  }
  // Compact summary: bodies and comments stay in issue_get so the list fits one agent tool result.
  const limitRaw=p.get('limit')??'100';
  if(!/^[1-9]\d{0,2}$/.test(limitRaw)||Number(limitRaw)>100) throw new CoreError(400,'invalid_input');
  const updatedSince=p.get('updated_since');
  if(updatedSince && !Number.isFinite(Date.parse(updatedSince))) throw new CoreError(400,'invalid_input');
  const selected=results.filter(r=>{const j=JSON.parse(r.body);return !j.linked_prs.length
    && (!p.get('labels')||p.get('labels')!.split(',').every(label=>j.labels.includes(label)))
    && (!p.get('assignee')||j.assignees.includes(p.get('assignee')))
    && (!updatedSince||Date.parse(j.github_updated_at)>=Date.parse(updatedSince));});
  const issues = selected.map(r => { const j = JSON.parse(r.body);
    return { number:j.number, title:j.title, state:j.state, labels:j.labels, updated_at:j.github_updated_at, version:r.version }; })
    .filter(r => state === 'all' || r.state === state);
  const hash = await sha256Hex(JSON.stringify(issues.map(r => [r.number,r.version])));
  return { body: { issues:issues.slice(0,Number(limitRaw)), total_count:issues.length, covered_through: coverage.covered_through, coverage: status === 'stale' ? 'partial' : 'complete',
    meta: { content_hash:hash, version:hash, cache_status:status, source:'github+d1', served_at:new Date().toISOString(),
      source_observed_at:coverage.covered_through, last_validated_at:coverage.reconciled_at, computed_at:coverage.reconciled_at } } };
}
export async function githubWebhook(r: Request, env: Env): Promise<Response> {
  if (!env.GITHUB_WEBHOOK_SECRET) return Response.json({error:'webhook_unavailable'},{status:501});
  const text = await r.text();
  if (new TextEncoder().encode(text).length > 1024 * 1024) return Response.json({error:'payload_too_large'},{status:413});
  if (!constantTimeEqual(r.headers.get('x-hub-signature-256') ?? '', `sha256=${await hmacHex(env.GITHUB_WEBHOOK_SECRET,text)}`))
    return Response.json({error:'invalid_signature'},{status:401});
  let data; try { data=JSON.parse(text); } catch { return Response.json({error:'invalid_input'},{status:400}); }
  const event=r.headers.get('x-github-event')??'';
  if (!PERSONAL_SOURCE_REPOS.includes(data.repository?.full_name) || !['issues','issue_comment','pull_request','pull_request_review','pull_request_review_comment','check_run','check_suite'].includes(event))
    return Response.json({ignored:true});
  const repo=data.repository.full_name;
  const caller={...connector,sourceRepos:[repo]};
  await writeAudit(env,{caller,operation:'github_webhook',correlationId:crypto.randomUUID(),result:'started'},new Date());
  // Invalidate every tracked namespace for this source, including reads not yet committed.
  const changedNumber=data.issue?.number??data.pull_request?.number;
  const epochNumber=event.startsWith('check_')?0:changedNumber;
  if(Number.isInteger(epochNumber)&&epochNumber>=0) {
    const {results}=await env.DB.prepare('SELECT DISTINCT tenant_id,namespace_id FROM issue_invalidation_epochs WHERE repo=?').bind(repo).all<any>();
    for(const row of results) {
      const args=[row.tenant_id,row.namespace_id,repo];
      await env.DB.batch([
        env.DB.prepare('INSERT INTO issue_invalidation_epochs VALUES (?,?,?,?,1) ON CONFLICT DO UPDATE SET epoch=epoch+1').bind(...args,epochNumber),
        ...['issue_heads','pull_heads'].map(table=>env.DB.prepare(`UPDATE ${table} SET invalidated=1,invalidation_epoch=invalidation_epoch+1 WHERE tenant_id=? AND namespace_id=? AND repo=?${epochNumber?' AND number=?':''}`)
          .bind(...args,...(epochNumber?[epochNumber]:[]))),
        ...['issue_coverage','pull_coverage'].map(table=>env.DB.prepare(`UPDATE ${table} SET reconciled_at='1970-01-01T00:00:00Z' WHERE tenant_id=? AND namespace_id=? AND repo=?`).bind(...args)),
      ]);
    }
  }
  if(event.startsWith('check_')) {
    const refs=data.check_run?.pull_requests??data.check_suite?.pull_requests??[];
    if(!refs.length) await invalidatePull(env,caller,repo);
    for(const ref of refs) if(Number.isInteger(ref.number)&&ref.number>0) await invalidatePull(env,caller,repo,ref.number);
    return Response.json({accepted:true,invalidated:true});
  }
  const number=data.issue?.number??data.pull_request?.number;
  if (!Number.isInteger(number) || number < 1) return Response.json({error:'invalid_input'},{status:400});
  const updated=Date.parse(data.comment?.updated_at ?? data.issue?.updated_at);
  if (Number.isFinite(updated)) await record(env,'webhook_lag','github',(Date.now()-updated)/1000);
  // Commit invalidation before contacting GitHub. Failed deliveries remain visibly stale.
  await env.DB.batch([
    env.DB.prepare('INSERT INTO issue_invalidation_epochs VALUES (?,?,?,?,1) ON CONFLICT DO UPDATE SET epoch=epoch+1')
      .bind(...scope(caller),repo,number),
    env.DB.prepare('UPDATE issue_heads SET invalidated=1,invalidation_epoch=invalidation_epoch+1 WHERE tenant_id=? AND namespace_id=? AND repo=? AND number=?')
      .bind(...scope(caller),repo,number),
    env.DB.prepare("UPDATE issue_coverage SET reconciled_at='1970-01-01T00:00:00Z' WHERE tenant_id=? AND namespace_id=? AND repo=?")
      .bind(...scope(caller),repo),
  ]);
  if(data.pull_request||data.issue?.pull_request) await invalidatePull(env,caller,repo,number);
  try {
    if(data.pull_request||data.issue?.pull_request) {
      await pullGet(env,caller,new URLSearchParams({repo,number:String(number),consistency:'validated'}),new Date());
    }
    await observe(env,caller,repo,number); return Response.json({accepted:true,number}); }
  catch { return Response.json({error:'github_unavailable',invalidated:true},{status:503}); }
}

export async function issueChanges(env: Env, c: Caller, p: URLSearchParams, now: Date): Promise<Outcome> {
  const repo=permitted(c,p.get('repo'));
  let coverage:any;
  const getCoverage=async()=>{
    const issue=await env.DB.prepare('SELECT * FROM issue_coverage WHERE tenant_id=? AND namespace_id=? AND repo=?').bind(...scope(c),repo).first<any>();
    const pull=await env.DB.prepare('SELECT * FROM pull_coverage WHERE tenant_id=? AND namespace_id=? AND repo=?').bind(...scope(c),repo).first<any>();
    const invalid=await env.DB.prepare('SELECT number FROM issue_heads WHERE tenant_id=? AND namespace_id=? AND repo=? AND invalidated=1 UNION SELECT number FROM pull_heads WHERE tenant_id=? AND namespace_id=? AND repo=? AND invalidated=1 LIMIT 1')
      .bind(...scope(c),repo,...scope(c),repo).first();
    const fresh=issue&&pull&&!invalid&&[issue,pull].every(row=>now.getTime()-Date.parse(row.reconciled_at)<=60000);
    return {coverage:fresh?'complete':'partial',covered_through:issue&&pull?[issue.covered_through,pull.covered_through].sort()[0]:null};
  };
  coverage=await getCoverage();
  if(coverage.coverage!=='complete') {
    try { await reconcile(env,c,repo); await reconcilePulls(env,c,repo); coverage=await getCoverage(); }
    catch { coverage={...await getCoverage(),coverage:'partial'}; }
  }
  // Use the core's authenticated, policy-bound cursor and pagination over the single feed.
  let cursor:string|null=null;
  if(p.has('cursor')) {
    try {
      const [payload,mac]=p.get('cursor')!.split('.');
      if(!constantTimeEqual(mac??'',await hmacHex(env.TOKEN_HMAC_KEY!,`issues:${repo}:${payload}`))) throw Error();
      cursor=JSON.parse(atob(payload));
      if(typeof cursor!=='string') throw Error();
    }catch{throw new CoreError(400,'invalid_cursor');}
  }
  const out=await changes(env,{...c,capabilities:[...c.capabilities,'context:read']},cursor,now);
  const payload=btoa(JSON.stringify(out.body.next_cursor));
  const nextCursor=payload+'.'+await hmacHex(env.TOKEN_HMAC_KEY!,`issues:${repo}:${payload}`);
  const events=[];
  for(const event of (out.body.events??[]) as any[]) {
    if(!['issue','pr'].includes(event.kind)||!event.name.startsWith(repo+'/')) continue;
    const table=event.kind==='issue'?'issue_snapshots':'pull_snapshots';
    const number=Number(event.name.slice(repo.length+1));
    const rows=await env.DB.prepare(`SELECT version,body FROM ${table} WHERE tenant_id=? AND namespace_id=? AND repo=? AND number=? AND version IN (?,?) ORDER BY version`)
      .bind(...scope(c),repo,number,event.version-1,event.version).all<any>();
    const previous=rows.results.find(r=>r.version===event.version-1);
    const current=rows.results.find(r=>r.version===event.version);
    const before=previous?JSON.parse(previous.body):{},after=current?JSON.parse(current.body):{};
    events.push({...event,number,changed_fields:Object.keys(after).filter(k=>JSON.stringify(before[k])!==JSON.stringify(after[k]))});
  }
  const resources=[];
  if(out.body.bootstrap) {
    for(const [table,kind] of [['issue_heads','issue'],['pull_heads','pr']]) {
      const {results}=await env.DB.prepare(`SELECT number,version FROM ${table} WHERE tenant_id=? AND namespace_id=? AND repo=?`)
        .bind(...scope(c),repo).all<any>();
      resources.push(...results.map(r=>({kind,number:r.number,version:r.version})));
    }
  }
  return {body:{bootstrap:!!out.body.bootstrap,resources,events,unchanged:events.length===0,
    next_cursor:nextCursor,has_more:out.body.has_more??false,meta:out.body.meta,
    coverage:coverage?.coverage??'partial',covered_through:coverage?.covered_through??null}};
}
