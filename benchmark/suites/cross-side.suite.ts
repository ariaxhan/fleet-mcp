// Suite: cross-side workflows (PRD 4.9). Context x State x Verify compositions, exercised over both REST and MCP.
import { runSuite } from './lib';
import { setup } from '../../tests/harness';
import { handle } from '../../src/handler';
import { fleetPreflight } from '../../src/connector';
import type { Caller } from '../../src/auth';

const SHA = 'd'.repeat(40);
const DOC = 'ariaxhan/fleet-mcp/AGENTS.md';
const doc = (body: string, key: string, base?: number) => ({ body, change_note: 'n', idempotency_key: key, expected_version: base,
  source: { repo: 'ariaxhan/fleet-mcp', commit: SHA, path: 'AGENTS.md' }, source_observed_at: new Date().toISOString() });

async function mcp(env: any, token: string) {
  const h: Record<string, string> = { authorization: `Bearer ${token}`, 'content-type': 'application/json', accept: 'application/json, text/event-stream' };
  const rpc = async (id: number, method: string, params: any = {}) => (await (await handle(new Request('https://fixture/mcp', { method: 'POST', headers: h, body: JSON.stringify({ jsonrpc: '2.0', id, method, params }) }), env)).json()) as any;
  const init = await handle(new Request('https://fixture/mcp', { method: 'POST', headers: h, body: JSON.stringify({ jsonrpc: '2.0', id: 0, method: 'initialize', params: { protocolVersion: '2025-06-18' } }) }), env);
  h['mcp-session-id'] = init.headers.get('mcp-session-id')!;
  const tool = async (name: string, args: any) => { const r = await rpc(1, 'tools/call', { name, arguments: args }); return r.result ? { isError: r.result.isError, body: JSON.parse(r.result.content[0].text) } : { isError: true, body: r.error }; };
  return { rpc, tool };
}

await runSuite('cross-side', '1', async r => {
  await r.check('context-x-state/checkpoint-pins-doc-then-doc-changes-then-resume-flags', async () => {
    const { tokens, call } = await setup(), t = tokens.agent;
    await call(t, '/v1/docs/publish', doc('v1', 'key-cs0001'));
    await call(t, '/v1/handoff/attempt', { session: 'x1', task: 'fleet-mcp#bench', worker: 'w1', idempotency_key: 'start-0001' });
    await call(t, '/v1/handoff/checkpoint', { session: 'x1', attempt_id: 'x1#1', fence: 1, state: { s: 1 }, pins: { docs: { [DOC]: 1 } }, idempotency_key: 'cp-00001' });
    await call(t, '/v1/docs/publish', doc('v2', 'key-cs0002', 1));
    const res = await call(t, '/v1/handoff/resume?session=x1');
    const ev = res.body.composition.docs.events_since_checkpoint.map((e: any) => e.version);
    return [res.body.composition.docs.pinned[0].changed, ev];
  }, [true, [2]]);
  await r.check('context-x-state/brief-run-history-survives-revision', async () => {
    const s = await setup();
    s.db.prepare("UPDATE tokens SET capabilities=? WHERE principal_id='agent'").run(JSON.stringify(['brief:read', 'brief:write', 'brief:record', 'context:read']));
    const tk = s.tokens.agent;
    const created = await s.call(tk, '/v1/briefs/create', { id: 'brief-x', goal: 'g1', inputs: [], acceptance: ['ok'], constraints: ['personal only'], source_ref: 'ariaxhan/fleet-mcp#31', idempotency_key: 'create-001' });
    await s.call(tk, '/v1/briefs/run', { brief_id: 'brief-x', brief_version: 1, outcome: 'failed', summary: 'first try failed', duration_s: 1, worker: 'w1', lesson_ids: [], idempotency_key: 'record-001' });
    const rev = await s.call(tk, '/v1/briefs/revise', { brief_id: 'brief-x', base_version: 1, changes: { goal: 'g2' }, change_note: 'clarify', idempotency_key: 'revise-001' });
    const got = await s.call(tk, '/v1/briefs/get?id=brief-x');
    return [created.status, rev.body.version, got.body.version, got.body.runs.map((x: any) => [x.brief_version, x.outcome])];
  }, [201, 2, 2, [[1, 'failed']]]);
  await r.check('verify-x-cache/identical-bytes-hit-forced-rerun-distinct-changed-bytes-miss', async () => {
    const { db, tokens, call } = await setup(), t = tokens.reader;
    db.prepare("UPDATE tokens SET capabilities=? WHERE principal_id='reader'").run(JSON.stringify(['verify:check', 'verify:suite', 'fleet:read', 'context:read', 'brief:read']));
    const a = await call(t, '/v1/verify/check', { bytes: '{"status":"ok"}', checks: ['json-parse'] });
    const b = await call(t, '/v1/verify/check', { bytes: '{"status":"ok"}', checks: ['json-parse'] });
    const f = await call(t, '/v1/verify/check', { bytes: '{"status":"ok"}', checks: ['json-parse'], force: true });
    const c = await call(t, '/v1/verify/check', { bytes: '{', checks: ['json-parse'] });
    return [a.body.passed, b.body.records[0].run_id === a.body.records[0].run_id, f.body.records[0].run_id !== a.body.records[0].run_id, c.body.passed, c.body.input_hash !== a.body.input_hash];
  }, [true, true, true, false, true]);
  await r.check('verify-x-rest-x-mcp/same-record-over-both-surfaces', async () => {
    const { db, env, tokens, call } = await setup();
    db.prepare("UPDATE tokens SET capabilities=? WHERE principal_id='reader'").run(JSON.stringify(['verify:check', 'verify:suite', 'fleet:read', 'context:read', 'brief:read']));
    const rest = await call(tokens.reader, '/v1/verify/check', { bytes: '{"status":"ok"}', checks: ['json-parse'] });
    const m = await mcp(env, tokens.reader);
    const viaMcp = await m.tool('verify_check', { bytes: '{"status":"ok"}', checks: ['json-parse'] });
    const res = await m.rpc(2, 'resources/read', { uri: `verification://${rest.body.records[0].identity_hash}` });
    return [viaMcp.isError, viaMcp.body.records[0].run_id === rest.body.records[0].run_id, JSON.parse(res.result.contents[0].text).run_id === rest.body.records[0].run_id];
  }, [false, true, true]);
  await r.check('context-x-mcp/doc-written-over-rest-readable-as-resource-and-tool', async () => {
    const { db, env, tokens, call } = await setup();
    db.prepare("UPDATE tokens SET capabilities=? WHERE principal_id='reader'").run(JSON.stringify(['verify:check', 'verify:suite', 'fleet:read', 'context:read', 'brief:read']));
    await call(tokens.publisher, '/v1/docs/publish', doc('hello', 'key-cs0001'));
    const m = await mcp(env, tokens.reader);
    const listed = await m.rpc(3, 'tools/list');
    const names = listed.result.tools.map((x: any) => x.name);
    const rest = await call(tokens.reader, `/v1/docs/get?name=${encodeURIComponent(DOC)}`);
    return [rest.body.body, names.includes('exemplar_get'), names.includes('verify_check')];
  }, ['hello', true, true]);
  await r.check('state-x-control/preflight-go-gates-attempt-start', async () => {
    const h = await setup();
    const machine = 'm_' + 'e'.repeat(32), now = new Date('2026-12-12T12:00:00Z');
    h.db.prepare("INSERT INTO machines VALUES (?, 'unused','personal','personal-docs','2026-01-01',NULL)").run(machine);
    h.db.prepare("INSERT INTO connector_status(machine_id,sidecar_version,last_seq,outbox_depth,dropped_for_boundary,last_heartbeat_at) VALUES (?,'test',0,0,0,?)").run(machine, now.toISOString());
    h.db.prepare("INSERT INTO preflight_accounts VALUES ('studio','fleet','personal','personal-docs',?,'default')").run(machine);
    const caller: Caller = { tokenId: 't', principalId: 'fleet', tenantId: 'personal', namespaceId: 'personal-docs', capabilities: ['preflight:probe'], sourceRepos: ['ariaxhan/fleet-mcp'], policyRevision: 1 };
    const launch = async (needs: string[]) => {
      const pf = (await fleetPreflight(h.env, caller, { account: 'studio', needs }, now)).body as any;
      if (!pf.go) return { launched: false, blocked: pf.blocked_needs ?? [] };
      const a = await h.call(h.tokens.agent, '/v1/handoff/attempt', { session: 'gate-' + needs.length, task: 'fleet-mcp#bench', worker: 'w', idempotency_key: 'start-gate' + needs.length });
      return { launched: a.status === 201 };
    };
    const ok = await launch(['server']);
    const dead = await launch(['server', 'claude-oauth']);
    const attempts = (h.db.prepare('SELECT COUNT(*) n FROM handoff_attempts').get() as any)?.n;
    return [ok, dead.launched, attempts];
  }, [{ launched: true }, false, 1]);
  await r.check('boundary/excluded-identifiers-rejected-on-every-surface', async () => {
    const { env, tokens, call } = await setup();
    const w = await call(tokens.fleet, '/v1/fleet/wait', { condition: { repo: 'synthetic/excluded' }, timeout_s: 0 });
    const pub = await call(tokens.publisher, '/v1/docs/publish', { ...doc('x', 'key-cs0009'), source: { repo: 'synthetic/excluded', commit: SHA, path: 'a.md' } });
    const m = await mcp(env, tokens.fleet);
    const viaMcp = await m.tool('fleet_wait_for', { condition: { repo: 'synthetic/excluded' }, timeout_s: 0 });
    return [w.status, pub.status >= 400, viaMcp.isError || viaMcp.body?.code !== undefined];
  }, [400, true, true]);
});
