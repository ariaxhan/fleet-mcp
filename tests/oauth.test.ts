import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { setup } from './harness';
import { handle } from '../src/handler';
import { authenticate, type Caller } from '../src/auth';
import { armGrant } from '../src/oauth';

const O = 'https://fixture';
const admin: Caller = { tokenId: 'administrator', principalId: 'owner', tenantId: 'personal', namespaceId: 'personal-docs',
  capabilities: ['admin', 'auth:manage', 'issue:read', 'recall:read'], sourceRepos: ['ariaxhan/fleet-mcp'], policyRevision: 1 };
const verifier = 'v'.repeat(50);
const challenge = createHash('sha256').update(verifier).digest('base64url');
const REDIRECT = 'https://muse.ai/api/hatch/oauth/callback';

async function fixture() {
  const h = await setup();
  (h.env as any).OAUTH_REDIRECT_HOSTS = 'muse.ai,platform.muse.ai';
  h.db.prepare(`INSERT INTO tokens VALUES ('administrator','verifier',1,'owner','personal','personal-docs','[]','[]','test','2026-01-01','2099-01-01T00:00:00Z',NULL)`).run();
  h.db.exec(`CREATE TABLE IF NOT EXISTS control_plane_assertion (value INTEGER CHECK(value=1)); CREATE TABLE IF NOT EXISTS token_lifecycle (token_id TEXT PRIMARY KEY,predecessor_id TEXT,overlap_deadline TEXT,reason TEXT)`);
  const req = (path: string, init?: RequestInit) => handle(new Request(O + path, init), h.env);
  const register = async (uris = [REDIRECT]) => req('/oauth/register', { method: 'POST', body: JSON.stringify({ client_name: 'Muse', redirect_uris: uris }) });
  const authQ = (client_id: string, extra: Record<string, string> = {}) => new URLSearchParams({ client_id, redirect_uri: REDIRECT, response_type: 'code',
    code_challenge: challenge, code_challenge_method: 'S256', state: 'st', resource: `${O}/mcp`, ...extra });
  return { ...h, req, register, authQ };
}
const arm = (env: any) => armGrant(env, admin, { principal_id: 'muse:runtime', capabilities: ['issue:read', 'recall:read'], source_repos: ['ariaxhan/fleet-mcp'] }, new Date());

test('metadata advertises the flow and /mcp 401 points at it', async () => {
  const { req } = await fixture();
  const prm = await (await req('/.well-known/oauth-protected-resource')).json() as any;
  assert.equal(prm.resource, `${O}/mcp`);
  const as = await (await req('/.well-known/oauth-authorization-server')).json() as any;
  assert.deepEqual(as.code_challenge_methods_supported, ['S256']);
  const r = await req('/mcp', { method: 'POST', body: '{}' });
  assert.equal(r.status, 401);
  assert.match(r.headers.get('www-authenticate') ?? '', /resource_metadata=/);
});

test('registration refuses return addresses off the allowlist', async () => {
  const { register } = await fixture();
  assert.equal((await register(['https://evil.example/cb'])).status, 400);
  assert.equal((await register(['http://muse.ai/cb'])).status, 400);
  assert.equal((await register()).status, 201);
});

test('without an armed grant nothing can be approved', async () => {
  const { register, req, authQ } = await fixture();
  const c = await (await register()).json() as any;
  assert.equal((await req('/oauth/authorize?' + authQ(c.client_id))).status, 403);
  const p = authQ(c.client_id); p.set('decision', 'approve');
  assert.equal((await req('/oauth/authorize', { method: 'POST', body: p })).status, 403);
});

test('approve once: code + PKCE yields a working scoped token; grant and code are single use', async () => {
  const { register, req, authQ, env } = await fixture();
  await arm(env);
  const c = await (await register()).json() as any;
  const consent = await req('/oauth/authorize?' + authQ(c.client_id));
  assert.equal(consent.status, 200); assert.match(await consent.text(), /Approve/);
  const gid = (await env.DB.prepare('SELECT grant_id FROM oauth_grants').first<any>()).grant_id;
  const p = authQ(c.client_id); p.set('decision', 'approve');
  assert.equal((await req('/oauth/authorize', { method: 'POST', body: p })).status, 403, 'approve must name the shown grant');
  p.set('grant_id', gid);
  const r = await req('/oauth/authorize', { method: 'POST', body: p });
  assert.equal(r.status, 302);
  const loc = new URL(r.headers.get('location')!);
  assert.equal(loc.origin + loc.pathname, REDIRECT); assert.equal(loc.searchParams.get('state'), 'st');
  const code = loc.searchParams.get('code')!;
  assert.equal((await req('/oauth/authorize', { method: 'POST', body: p })).status, 403, 'grant consumed');
  const ex = (v: string) => req('/oauth/token', { method: 'POST', body: new URLSearchParams({ grant_type: 'authorization_code', code, client_id: c.client_id, redirect_uri: REDIRECT, code_verifier: v }) });
  assert.equal((await ex('w'.repeat(50))).status, 400, 'wrong verifier');
  const t = await ex(verifier); const body = await t.json() as any;
  assert.equal(t.status, 200); assert.match(body.access_token, /^fmt_/);
  const caller = await authenticate(new Request(O, { headers: { authorization: `Bearer ${body.access_token}` } }), env, new Date());
  assert.equal(caller?.principalId, 'muse:runtime'); assert.deepEqual(caller?.capabilities, ['issue:read', 'recall:read']);
  assert.equal((await ex(verifier)).status, 400, 'code reuse');
});

test('a wrong redirect or missing PKCE never yields a code', async () => {
  const { register, req, authQ, env } = await fixture();
  await arm(env);
  const c = await (await register()).json() as any;
  assert.equal((await req('/oauth/authorize?' + authQ(c.client_id, { redirect_uri: 'https://muse.ai/other' }))).status, 400);
  const r = await req('/oauth/authorize?' + authQ(c.client_id, { code_challenge_method: 'plain' }));
  assert.equal(new URL(r.headers.get('location')!).searchParams.get('error'), 'invalid_request');
});

test('arming needs admin and auth:manage', async () => {
  const { env } = await fixture();
  await assert.rejects(armGrant(env, { ...admin, capabilities: ['admin'] }, { principal_id: 'x', capabilities: [], source_repos: [] }, new Date()), /forbidden/);
  await assert.rejects(armGrant(env, admin, { principal_id: 'x', capabilities: ['nonexistent'], source_repos: [] }, new Date()), /invalid_input/);
  await assert.rejects(armGrant(env, admin, { principal_id: 'x', capabilities: ['issue:read'], source_repos: ['someone/else'] }, new Date()), /invalid_input/);
});
