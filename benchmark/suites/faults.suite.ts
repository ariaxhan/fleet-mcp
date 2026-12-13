// Suite: credential and connector faults (execution plan R5 fault injection). Preflight must report
// expired, missing, unknown and mid-run-expiring credentials as explicit non-go states, and never leak secrets.
import { runSuite } from './lib';
import { setup } from '../../tests/harness';
import { fleetPreflight } from '../../src/connector';
import type { Caller } from '../../src/auth';

const machine = 'm_' + 'd'.repeat(32);
const caller: Caller = { tokenId: 'test', principalId: 'fleet', tenantId: 'personal', namespaceId: 'personal-docs',
  capabilities: ['preflight:probe'], sourceRepos: ['ariaxhan/fleet-mcp'], policyRevision: 1 };
const now = new Date('2026-12-12T12:00:00Z');
async function rig() {
  const h = await setup();
  h.db.prepare("INSERT INTO machines VALUES (?, 'unused','personal','personal-docs','2026-01-01',NULL)").run(machine);
  h.db.prepare("INSERT INTO connector_status(machine_id,sidecar_version,last_seq,outbox_depth,dropped_for_boundary,last_heartbeat_at) VALUES (?,'test',0,0,0,?)").run(machine, now.toISOString());
  h.db.prepare("INSERT INTO preflight_accounts VALUES ('studio','fleet','personal','personal-docs',?,'default')").run(machine);
  const check = async (input: any, c = caller) => (await fleetPreflight(h.env, c, { account: 'studio', ...input }, now)).body as any;
  return { ...h, check };
}
async function withFetch<T>(impl: typeof fetch, fn: () => Promise<T>): Promise<T> {
  const original = globalThis.fetch; globalThis.fetch = impl;
  try { return await fn(); } finally { globalThis.fetch = original; }
}
const SECRET = 'fixture-secret-do-not-leak';

await runSuite('faults', '1', async r => {
  // Server credential faults: [token name, expected HTTP status on a read].
  for (const [name, want] of [['reader', 200], ['expired', 401], ['norepo', 200]] as const) {
    await r.check(`token/${name}-status`, async () => (await (await setup()).call((await setup()).tokens[name], '/v1/docs/list')).status, want);
  }
  await r.check('token/missing-bearer-401', async () => {
    const { env } = await setup(); const { handle } = await import('../../src/handler');
    return (await handle(new Request('https://fixture/v1/docs/list'), env)).status;
  }, 401);
  await r.check('token/unknown-well-formed-401', async () => {
    const s = await setup(); return (await s.call('fmt_' + 'f'.repeat(32) + '.' + 'A'.repeat(43), '/v1/docs/list')).status;
  }, 401);
  await r.check('token/malformed-401', async () => (await (await setup()).call('not-a-token', '/v1/docs/list')).status, 401);
  await r.check('token/revoked-mid-run-401-after-200', async () => {
    const s = await setup();
    const before = (await s.call(s.tokens.reader, '/v1/docs/list')).status;
    s.db.prepare("UPDATE tokens SET revoked_at='2026-12-01' WHERE principal_id='reader'").run();
    return [before, (await s.call(s.tokens.reader, '/v1/docs/list')).status];
  }, [200, 401]);
  await r.check('token/expiring-mid-run-401-after-200', async () => {
    const s = await setup();
    const before = (await s.call(s.tokens.reader, '/v1/docs/list')).status;
    s.db.prepare("UPDATE tokens SET expires_at='2000-01-01T00:00:00Z' WHERE principal_id='reader'").run();
    return [before, (await s.call(s.tokens.reader, '/v1/docs/list')).status];
  }, [200, 401]);
  await r.check('capability/missing-capability-403', async () => {
    const s = await setup(); return (await s.call(s.tokens.reader, '/v1/fleet/list')).status;
  }, 403);
  // Connector faults.
  await r.check('connector/offline-blocks-local-needs-only', async () => {
    const h = await rig(); h.db.prepare('DELETE FROM connector_status').run();
    const res = await h.check({ needs: ['server', 'claude-oauth', 'unsupported'] });
    return [res.checks[0].status, res.blocked_needs, res.checks[1].reason_code, res.go];
  }, ['live', ['claude-oauth', 'unsupported'], 'connector_offline', false]);
  await r.check('connector/foreign-account-rejected', async () => {
    const h = await rig();
    try { await h.check({ needs: [] }, { ...caller, principalId: 'foreign' }); return 'accepted'; } catch (e: any) { return /account_not_found/.test(String(e.message ?? e.code ?? e)); }
  }, true);
  await r.check('connector/missing-capability-forbidden', async () => {
    const h = await rig();
    try { await h.check({ needs: [] }, { ...caller, capabilities: [] }); return 'accepted'; } catch (e: any) { return /forbidden/.test(String(e.message ?? e.code ?? e)); }
  }, true);
  await r.check('connector/stale-probe-is-never-go', async () => {
    const h = await rig();
    h.db.prepare('INSERT INTO probe_results VALUES (?,?,?,?,?,?)').run(machine, 'github', 'live', 'ok', '2026-12-12T11:59:59Z', now.toISOString());
    const res = await h.check({ needs: ['github'] });
    return [res.go, !!res.checks[0].job_id];
  }, [false, true]);
  await r.check('connector/probe-completes-only-with-new-observation', async () => {
    const h = await rig();
    h.db.prepare('INSERT INTO probe_results VALUES (?,?,?,?,?,?)').run(machine, 'github', 'live', 'ok', '2026-12-12T11:59:59Z', now.toISOString());
    const id = (await h.check({ needs: ['github'] })).checks[0].job_id;
    h.db.prepare("UPDATE connector_jobs SET status='done' WHERE job_id=?").run(id);
    const stale = (await h.check({ needs: ['github'], job_ids: { github: id } })).go;
    h.db.prepare('UPDATE probe_results SET source_observed_at=?').run(now.toISOString());
    const fresh = (await h.check({ needs: ['github'], job_ids: { github: id } })).go;
    return [stale, fresh];
  }, [false, true]);
  // Upstream GitHub faults: mid-run expiry (200 then 401), 500, network error; never leak provider text or the token.
  for (const [label, impl, want] of [
    ['http-200', async () => new Response('x', { status: 200 }), true],
    ['http-401-expired', async () => new Response('private provider detail', { status: 401 }), false],
    ['http-403', async () => new Response('private provider detail', { status: 403 }), false],
    ['http-500', async () => new Response('private provider detail', { status: 500 }), false],
    ['network-error', async () => { throw new Error('connect ECONNREFUSED ' + SECRET); }, false],
  ] as const) {
    await r.check(`github/${label}-go-and-no-leak`, async () => {
      const h = await rig(); h.env.GITHUB_TOKEN = SECRET;
      return await withFetch(impl as unknown as typeof fetch, async () => {
        const res = await h.check({ needs: ['server:github'] });
        const text = JSON.stringify(res);
        return [res.go, text.includes(SECRET), text.includes('private provider detail')];
      });
    }, [want, false, false]);
  }
  await r.check('github/mid-run-expiry-200-then-401', async () => {
    const h = await rig(); h.env.GITHUB_TOKEN = SECRET; let n = 0;
    return await withFetch((async () => new Response('x', { status: ++n === 1 ? 200 : 401 })) as unknown as typeof fetch, async () => {
      const a = await h.check({ needs: ['server:github'] }); const b = await h.check({ needs: ['server:github'] });
      return [a.go, b.checks[0].status, n];
    });
  }, [true, 'expired', 2]);
  await r.check('github/missing-token-is-not-go', async () => {
    const h = await rig(); delete (h.env as any).GITHUB_TOKEN;
    return await withFetch((async () => new Response('x', { status: 200 })) as unknown as typeof fetch, async () => (await h.check({ needs: ['server:github'] })).go);
  }, false);
  await r.check('github/redirect-refused', async () => {
    const h = await rig(); h.env.GITHUB_TOKEN = SECRET; let redirect: unknown;
    await withFetch((async (_u: unknown, init?: RequestInit) => { redirect = init?.redirect; return new Response('x', { status: 200 }); }) as unknown as typeof fetch, () => h.check({ needs: ['server:github'] }));
    return redirect;
  }, 'error');
});
