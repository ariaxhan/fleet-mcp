import type { Env } from './handler';
import { type Caller, hex, sha256Hex, writeCompletionAudit } from './auth';
import { CoreError, PERSONAL_SOURCE_REPOS, type Outcome } from './core';
import { issueToken } from './token-admin';

// OAuth 2.1 authorization-code + PKCE for hosted MCP clients (muse-asks#125).
// Approval needs an armed single-use grant (admin route) and a redirect host on OAUTH_REDIRECT_HOSTS,
// so a stranger can neither mint a token nor receive a code. The token is an ordinary fmt_ token.

const HOUR = 3_600_000;
const rand = (n = 32) => btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(n)))).replace(/=/g, '').replace(/\+/g, '-').replace(/\//g, '_');
const json = (v: unknown, status = 200, extra: Record<string, string> = {}) =>
  Response.json(v, { status, headers: { 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', ...extra } });
const err = (error: string, status = 400) => json({ error }, status);
const hosts = (env: Env) => (env.OAUTH_REDIRECT_HOSTS ?? '').split(',').map(s => s.trim()).filter(Boolean);
export const resourceUrl = (origin: string) => `${origin}/mcp`;
export const challengeHeader = (origin: string) =>
  `Bearer resource_metadata="${origin}/.well-known/oauth-protected-resource"`;

function redirectAllowed(env: Env, uri: unknown): uri is string {
  if (typeof uri !== 'string') return false;
  try { const u = new URL(uri); return u.protocol === 'https:' && !u.username && !u.password && !u.hash && hosts(env).includes(u.hostname); }
  catch { return false; }
}

/** Admin: arm one single-use grant. Spec is validated now by the same rules token issuance applies later. */
export async function armGrant(env: Env, c: Caller, input: any, now: Date): Promise<Outcome> {
  if (!c.capabilities.includes('admin') || !c.capabilities.includes('auth:manage')) throw new CoreError(403, 'forbidden');
  const hours = input?.ttl_hours ?? 168;
  const caps = input?.capabilities, repos = input?.source_repos;
  if (!input || typeof input.principal_id !== 'string' || !/^[\w:.-]{1,128}$/.test(input.principal_id)
    || !Array.isArray(caps) || !caps.length || caps.some((v: unknown) => typeof v !== 'string' || !c.capabilities.includes(v))
    || !Array.isArray(repos) || repos.some((v: unknown) => typeof v !== 'string' || !c.sourceRepos.includes(v) || !PERSONAL_SOURCE_REPOS.includes(v))
    || !Number.isInteger(hours) || hours < 1 || hours > 336) throw new CoreError(400, 'invalid_input');
  const id = hex(crypto.getRandomValues(new Uint8Array(16)).buffer);
  const spec = { principal_id: input.principal_id, capabilities: input.capabilities, source_repos: input.source_repos };
  const expires = new Date(now.getTime() + hours * HOUR).toISOString();
  await env.DB.prepare('INSERT INTO oauth_grants (grant_id,caller,spec,expires_at) VALUES (?,?,?,?)')
    .bind(id, JSON.stringify(c), JSON.stringify(spec), expires).run();
  return { body: { grant_id: id, expires_at: expires, ...spec }, status: 201, targetId: id };
}

const openGrant = (env: Env, now: Date) => env.DB.prepare(
  'SELECT * FROM oauth_grants WHERE consumed_at IS NULL AND expires_at>? ORDER BY expires_at LIMIT 1').bind(now.toISOString()).first<any>();

export async function handleOAuth(request: Request, env: Env): Promise<Response | null> {
  const url = new URL(request.url), path = url.pathname, origin = url.origin, now = new Date();
  if (path === '/.well-known/oauth-protected-resource' || path === '/.well-known/oauth-protected-resource/mcp')
    return json({ resource: resourceUrl(origin), authorization_servers: [origin], bearer_methods_supported: ['header'] });
  if (path === '/.well-known/oauth-authorization-server' || path === '/.well-known/openid-configuration')
    return json({ issuer: origin, authorization_endpoint: `${origin}/oauth/authorize`, token_endpoint: `${origin}/oauth/token`,
      registration_endpoint: `${origin}/oauth/register`, response_types_supported: ['code'], grant_types_supported: ['authorization_code'],
      code_challenge_methods_supported: ['S256'], token_endpoint_auth_methods_supported: ['none', 'client_secret_post', 'client_secret_basic'] });
  if (path === '/oauth/register') return request.method === 'POST' ? register(request, env, now) : err('method_not_allowed', 405);
  if (path === '/oauth/authorize') return authorize(request, env, url, now);
  if (path === '/oauth/token') return request.method === 'POST' ? token(request, env, now) : err('method_not_allowed', 405);
  return null;
}

async function register(request: Request, env: Env, now: Date) {
  let body: any; try { body = await request.json(); } catch { return err('invalid_client_metadata'); }
  const uris = body?.redirect_uris;
  const n = await env.DB.prepare('SELECT COUNT(*) AS n FROM oauth_clients').first<any>();
  if (Number(n?.n) >= 50) return err('registration_closed', 403);
  if (!Array.isArray(uris) || !uris.length || uris.length > 5 || !uris.every(u => redirectAllowed(env, u))) return err('invalid_redirect_uri');
  const method = body.token_endpoint_auth_method ?? 'none';
  if (!['none', 'client_secret_post', 'client_secret_basic'].includes(method)) return err('invalid_client_metadata');
  const id = `fmc_${rand(16)}`, secret = method === 'none' ? null : rand();
  const name = typeof body.client_name === 'string' ? body.client_name.slice(0, 80) : null;
  await env.DB.prepare('INSERT INTO oauth_clients VALUES (?,?,?,?,?)')
    .bind(id, name, JSON.stringify(uris), secret ? await sha256Hex(secret) : null, now.toISOString()).run();
  return json({ client_id: id, client_name: name, redirect_uris: uris, token_endpoint_auth_method: method,
    grant_types: ['authorization_code'], response_types: ['code'], ...(secret ? { client_secret: secret, client_secret_expires_at: 0 } : {}) }, 201);
}

const esc = (s: string) => s.replace(/[&<>"']/g, ch => `&#${ch.charCodeAt(0)};`);
const page = (title: string, inner: string, status = 200) => new Response(
  `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(title)}</title>`
  + `<body style="font:16px/1.5 Georgia,serif;max-width:32rem;margin:3rem auto;padding:0 1rem;color:#222"><h1 style="font-size:1.4rem">${esc(title)}</h1>${inner}</body>`,
  { status, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-frame-options': 'DENY',
    'content-security-policy': "default-src 'none'; style-src 'unsafe-inline'; form-action 'self' https:" } });

async function authorize(request: Request, env: Env, url: URL, now: Date) {
  const p = request.method === 'POST' ? new URLSearchParams(await request.text()) : url.searchParams;
  const q = Object.fromEntries(['client_id', 'redirect_uri', 'state', 'code_challenge', 'code_challenge_method', 'response_type', 'resource', 'scope'].map(k => [k, p.get(k) ?? '']));
  const client = q.client_id ? await env.DB.prepare('SELECT * FROM oauth_clients WHERE client_id=?').bind(q.client_id).first<any>() : null;
  // Never redirect to an unverified URI: these errors render here.
  if (!client || !JSON.parse(client.redirect_uris).includes(q.redirect_uri) || !redirectAllowed(env, q.redirect_uri))
    return page('Connection refused', '<p>This client or return address is not registered with Fleet.</p>', 400);
  const back = (params: Record<string, string>) => {
    const u = new URL(q.redirect_uri); for (const [k, v] of Object.entries(params)) u.searchParams.set(k, v);
    if (q.state) u.searchParams.set('state', q.state); return Response.redirect(u.toString(), 302);
  };
  if (q.response_type !== 'code' || q.code_challenge_method !== 'S256' || !/^[\w-]{43,128}$/.test(q.code_challenge))
    return back({ error: 'invalid_request' });
  if (q.resource && q.resource !== resourceUrl(url.origin)) return back({ error: 'invalid_target' });
  const grant = request.method === 'POST'
    ? await env.DB.prepare('SELECT * FROM oauth_grants WHERE grant_id=? AND consumed_at IS NULL AND expires_at>?').bind(p.get('grant_id') ?? '', now.toISOString()).first<any>()
    : await openGrant(env, now);
  if (!grant) return page('Nothing to approve', '<p>No Fleet connection is armed right now. Ask the Fleet owner lane to arm one, then retry.</p>', 403);
  const spec = JSON.parse(grant.spec);
  if (request.method !== 'POST') {
    const hidden = Object.entries({ ...q, grant_id: grant.grant_id }).map(([k, v]) => `<input type="hidden" name="${esc(k)}" value="${esc(v)}">`).join('');
    return page('Approve Fleet connection', `<p><b>${esc(client.client_name ?? 'A client')}</b> (returns to ${esc(new URL(q.redirect_uri).hostname)}) asks for Fleet access.</p>`
      + `<p>Access: ${esc(spec.capabilities.join(', '))}<br>Repos: ${esc(spec.source_repos.join(', ') || 'none')}<br>Approval expires ${esc(grant.expires_at)}.</p>`
      + `<form method="post">${hidden}<button name="decision" value="approve" style="font:inherit;padding:.6rem 1.4rem">Approve</button> `
      + `<button name="decision" value="deny" style="font:inherit;padding:.6rem 1.4rem">Deny</button></form>`);
  }
  if (p.get('decision') !== 'approve') return back({ error: 'access_denied' });
  const took = await env.DB.prepare('UPDATE oauth_grants SET consumed_at=?,consumed_client=? WHERE grant_id=? AND consumed_at IS NULL')
    .bind(now.toISOString(), client.client_id, grant.grant_id).run() as any;
  if ((took?.meta?.changes ?? took?.changes ?? 0) !== 1) return page('Already used', '<p>This approval was already used. Ask for a fresh one.</p>', 409);
  const code = rand();
  await env.DB.prepare('INSERT INTO oauth_codes (code_hash,grant_id,client_id,redirect_uri,challenge,expires_at) VALUES (?,?,?,?,?,?)')
    .bind(await sha256Hex(code), grant.grant_id, client.client_id, q.redirect_uri, q.code_challenge, new Date(now.getTime() + 600_000).toISOString()).run();
  return back({ code, iss: url.origin });
}

async function token(request: Request, env: Env, now: Date) {
  const p = new URLSearchParams(await request.text());
  let clientId = p.get('client_id') ?? '', secret = p.get('client_secret');
  const basic = /^Basic (.+)$/.exec(request.headers.get('authorization') ?? '');
  if (basic) { try { const [i, s] = atob(basic[1]).split(':'); clientId = decodeURIComponent(i); secret = decodeURIComponent(s ?? ''); } catch { return err('invalid_client', 401); } }
  if (p.get('grant_type') !== 'authorization_code') return err('unsupported_grant_type');
  const client = await env.DB.prepare('SELECT * FROM oauth_clients WHERE client_id=?').bind(clientId).first<any>();
  if (!client || (client.secret_hash && (!secret || await sha256Hex(secret) !== client.secret_hash))) return err('invalid_client', 401);
  const hash = await sha256Hex(p.get('code') ?? '');
  const row = await env.DB.prepare('SELECT * FROM oauth_codes WHERE code_hash=?').bind(hash).first<any>();
  const verifier = p.get('code_verifier') ?? '';
  const computed = btoa(String.fromCharCode(...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier)))))
    .replace(/=/g, '').replace(/\+/g, '-').replace(/\//g, '_');
  if (!row || row.used_at || row.client_id !== clientId || row.redirect_uri !== p.get('redirect_uri')
    || Date.parse(row.expires_at) <= now.getTime() || computed !== row.challenge) return err('invalid_grant');
  const used = await env.DB.prepare('UPDATE oauth_codes SET used_at=? WHERE code_hash=? AND used_at IS NULL').bind(now.toISOString(), hash).run() as any;
  if ((used?.meta?.changes ?? used?.changes ?? 0) !== 1) return err('invalid_grant');
  const grant = await env.DB.prepare('SELECT * FROM oauth_grants WHERE grant_id=?').bind(row.grant_id).first<any>();
  try {
    const actor: Caller = JSON.parse(grant.caller);
    const ns = await env.DB.prepare('SELECT policy_revision FROM namespaces WHERE tenant_id=? AND namespace_id=?').bind(actor.tenantId, actor.namespaceId).first<any>();
    actor.policyRevision = Number(ns?.policy_revision);
    const out = await issueToken(env, actor, { ...JSON.parse(grant.spec), reason: 'issue', idempotency_key: `oauth-${row.grant_id}` }, now);
    if (typeof out.body.token !== 'string') return err('invalid_grant');
    await writeCompletionAudit(env, { caller: actor, operation: 'token_issue', correlationId: crypto.randomUUID(), result: 'ok', targetId: String(out.body.token_id), reasonCode: 'issue' }, now);
    return json({ access_token: out.body.token, token_type: 'Bearer', expires_in: Math.floor((Date.parse(String(out.body.expires_at)) - now.getTime()) / 1000) });
  } catch (e) { return err(e instanceof CoreError ? 'invalid_grant' : 'server_error', e instanceof CoreError ? 400 : 500); }
}
