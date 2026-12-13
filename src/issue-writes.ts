import type { Env } from './handler';
import type { Caller } from './auth';
import { sha256Hex } from './auth';
import { invalidatePull } from './pulls';
import { CoreError, PERSONAL_SOURCE_REPOS, type Outcome } from './core';

export async function issueComment(env: Env, c: Caller, input: any, now: Date): Promise<Outcome> {
  if (!c.capabilities.includes('issue:comment')) throw new CoreError(403, 'forbidden');
  const repo = input?.repo;
  if (typeof repo !== 'string' || !PERSONAL_SOURCE_REPOS.includes(repo) || !c.sourceRepos.includes(repo))
    throw new CoreError(403, 'source_not_allowlisted');
  if (!Number.isInteger(input.number) || input.number < 1 || input.number > 999999999
    || typeof input.body !== 'string' || !input.body.trim() || input.body.length > 60000
    || typeof input.idempotency_key !== 'string' || !/^[\w.-]{8,128}$/.test(input.idempotency_key))
    throw new CoreError(400, 'invalid_input');
  if (!env.GITHUB_TOKEN) throw new CoreError(503, 'github_write_unavailable');
  const { number, body, idempotency_key: key } = input;
  const hash = await sha256Hex(JSON.stringify([repo, number, body]));
  const args = [c.tenantId, c.namespaceId, c.tokenId, key];
  const prior = () => env.DB.prepare(`SELECT * FROM issue_comment_writes
    WHERE tenant_id=? AND namespace_id=? AND token_id=? AND idempotency_key=?`).bind(...args).first<any>();
  const marker = `<!-- fleet-comment:${await sha256Hex(JSON.stringify([...args, hash]))} -->`;
  let row = await prior(), reserved = false;
  if (!row) {
    try {
      await env.DB.prepare('INSERT INTO issue_comment_writes VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)')
        .bind(...args, hash, repo, number, marker, now.toISOString()).run();
      reserved = true;
    } catch (e) { row = await prior(); if (!row) throw e; }
  }
  if (row?.request_hash !== undefined && row.request_hash !== hash) throw new CoreError(409, 'idempotency_conflict');
  const headers = { authorization: `Bearer ${env.GITHUB_TOKEN}`, accept: 'application/vnd.github+json',
    'content-type': 'application/json', 'user-agent': 'fleet-mcp', 'x-github-api-version': '2022-11-28' };
  const url = `https://api.github.com/repos/${repo}/issues/${number}/comments`;
  const invalidate = async () => { await env.DB.batch([
    env.DB.prepare('UPDATE issue_heads SET invalidated=1,invalidation_epoch=invalidation_epoch+1 WHERE tenant_id=? AND namespace_id=? AND repo=? AND number=?')
      .bind(c.tenantId,c.namespaceId,repo,number),
    env.DB.prepare("UPDATE issue_coverage SET reconciled_at='1970-01-01T00:00:00Z' WHERE tenant_id=? AND namespace_id=? AND repo=?")
      .bind(c.tenantId,c.namespaceId,repo),
  ]); await invalidatePull(env,c,repo,number); };
  if (row?.result) { await invalidate(); return { body: { ...JSON.parse(row.result), replayed: true } }; }
  const finish = async (comment: any, replayed: boolean): Promise<Outcome> => {
    if (!Number.isSafeInteger(comment?.id) || typeof comment.html_url !== 'string') throw new CoreError(503,'github_response_invalid');
    const result = { repo:repo, number, comment_id:comment.id, html_url:comment.html_url };
    // Invalidation precedes the receipt so a replay cannot report success over a fresh-looking old snapshot.
    await invalidate();
    await env.DB.prepare(`UPDATE issue_comment_writes SET result=?
      WHERE tenant_id=? AND namespace_id=? AND token_id=? AND idempotency_key=?`)
      .bind(JSON.stringify(result),...args).run();
    return { body:{...result,replayed}, status:replayed ? 200 : 201, targetId:`${repo}/${number}`, digest:hash };
  };
  if (!reserved) {
    // Recover an accepted POST whose response or D1 receipt was lost. Never retry the POST:
    // GitHub does not offer an atomic idempotency key, and a timed-out request may still finish.
    for (let page=1;page<=20;page++) {
      const response = await fetch(`${url}?per_page=100&page=${page}`, {headers,redirect:'manual',signal:AbortSignal.timeout(10000)});
      if (!response.ok) throw new CoreError(503,'github_unavailable');
      const comments = await response.json() as any[];
      if (!Array.isArray(comments)) throw new CoreError(503,'github_response_invalid');
      const found = comments.find(comment => comment.body === `${body}\n\n${marker}`);
      if (found) return finish(found,true);
      if (comments.length < 100) break;
    }
    throw new CoreError(409,'comment_write_pending');
  }
  await invalidate();
  try {
    const response = await fetch(url, {method:'POST',headers,body:JSON.stringify({body:`${body}\n\n${marker}`}),
      redirect:'manual',signal:AbortSignal.timeout(10000)});
    if (!response.ok) throw new CoreError(503,'github_unavailable');
    return await finish(await response.json(),false);
  } catch (e) {
    // A lost response may still mean the comment was accepted. Keep snapshots stale.
    await invalidate();
    // The durable reservation survives every ambiguous outcome, including process death.
    if (e instanceof CoreError) throw e;
    throw new CoreError(503,'comment_write_uncertain');
  }
}
