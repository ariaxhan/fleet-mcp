// Suite: source freshness (PRD 4.5, 4.6). Staleness is explicit, newer sources are never silently substituted.
import { runSuite } from './lib';
import { setup } from '../../tests/harness';
import { freshnessStatus, CacheError } from '../../src/cache';

const NOW = new Date('2026-12-10T12:00:00Z');
const ago = (s: number) => new Date(NOW.getTime() - s * 1000).toISOString();
const SHA = 'c'.repeat(40);
const doc = (body: string, key: string, expected?: number) => ({ body, change_note: 'n', idempotency_key: key, expected_version: expected,
  source: { repo: 'ariaxhan/fleet-mcp', commit: SHA, path: 'AGENTS.md' }, source_observed_at: new Date().toISOString() });
const NAME = encodeURIComponent('ariaxhan/fleet-mcp/AGENTS.md');

await runSuite('freshness', '1', async r => {
  // Freshness decision table: [age s, request, expected]. 'unmet' is the explicit freshness_unmet error.
  const table: [number, any, string][] = [
    [30, { maxAgeS: 60 }, 'fresh'], [60, { maxAgeS: 60 }, 'fresh'], [61, { maxAgeS: 60 }, 'unmet'],
    [61, { maxAgeS: 60, allowStale: true }, 'stale'], [0, { maxAgeS: 0 }, 'fresh'], [1, { maxAgeS: 0 }, 'unmet'],
    [100, { defaultTtlS: 30 }, 'unmet'], [10, { defaultTtlS: 30 }, 'fresh'], [1e9, { defaultTtlS: null }, 'fresh'],
  ];
  for (const [age, req, want] of table) {
    await r.check(`decision/age${age}-${JSON.stringify(req)}`, () => {
      try { return freshnessStatus(ago(age), NOW, req); } catch (e) { return e instanceof CacheError && e.code === 'freshness_unmet' ? 'unmet' : 'other'; }
    }, want);
  }
  await r.check('doc/new-version-is-served-not-stale-copy', async () => {
    const { tokens, call } = await setup();
    await call(tokens.publisher, '/v1/docs/publish', doc('one', 'key-fr0001'));
    const a = await call(tokens.reader, `/v1/docs/get?name=${NAME}`);
    await call(tokens.publisher, '/v1/docs/publish', doc('two', 'key-fr0002', 1));
    const b = await call(tokens.reader, `/v1/docs/get?name=${NAME}`);
    const old = await call(tokens.reader, `/v1/docs/get?name=${NAME}&version=1`);
    return [a.body.body, b.body.body, old.body.body];
  }, ['one', 'two', 'one']);
  await r.check('doc/stale-expected-version-write-rejected', async () => {
    const { tokens, call } = await setup();
    await call(tokens.publisher, '/v1/docs/publish', doc('one', 'key-fr0001'));
    await call(tokens.publisher, '/v1/docs/publish', doc('two', 'key-fr0002', 1));
    const lost = await call(tokens.publisher, '/v1/docs/publish', doc('three', 'key-fr0003', 1));
    return lost.status;
  }, 409);
  await r.check('feed/change-visible-after-publish-and-cursor-advances', async () => {
    const { tokens, call } = await setup();
    const boot = await call(tokens.reader, '/v1/changes');
    await call(tokens.publisher, '/v1/docs/publish', doc('one', 'key-fr0001'));
    const next = await call(tokens.reader, '/v1/changes?cursor=' + encodeURIComponent(boot.body.next_cursor));
    const again = await call(tokens.reader, '/v1/changes?cursor=' + encodeURIComponent(next.body.next_cursor));
    return [next.status, (next.body.changes ?? next.body.events ?? []).length >= 1, (again.body.changes ?? again.body.events ?? []).length];
  }, [200, true, 0]);
  await r.check('feed/expired-cursor-is-explicit-410', async () => {
    const { db, tokens, call } = await setup();
    await call(tokens.publisher, '/v1/docs/publish', doc('v1', 'key-fr0001'));
    const early = (await call(tokens.reader, '/v1/changes')).body.next_cursor;
    for (let i = 2; i <= 4; i++) await call(tokens.publisher, '/v1/docs/publish', doc(`v${i}`, `key-fr000${i}`, i - 1));
    db.exec('DELETE FROM outbox WHERE seq < 3; DELETE FROM change_events WHERE seq < 3');
    const stale = await call(tokens.reader, '/v1/changes?cursor=' + encodeURIComponent(early));
    return [stale.status, stale.body.error, !!stale.body.next_cursor];
  }, [410, 'cursor_expired', true]);
  await r.check('flight/latest-observation-wins-over-arrival-order', async () => {
    const { db, tokens, call } = await setup();
    const machine = 'm_' + 'a'.repeat(32);
    db.prepare("INSERT INTO machines VALUES (?, 'unused','personal','personal-docs','2026-01-01',NULL)").run(machine);
    db.prepare("INSERT INTO connector_status(machine_id,sidecar_version,last_seq,outbox_depth,dropped_for_boundary,last_heartbeat_at) VALUES (?,'test',0,0,0,?)").run(machine, NOW.toISOString());
    const ev = (state: string, observed: string) => {
      db.prepare(`INSERT INTO change_events (tenant_id,namespace_id,kind,name,version,change_kind,source_repo,actor_principal_id,created_at) VALUES ('personal','personal-docs','fleet_event',?,1,'created','ariaxhan/fleet-mcp','t',?)`).run('flight/' + state, observed);
      const seq = (db.prepare('SELECT MAX(seq) s FROM change_events').get() as any).s;
      db.prepare('INSERT INTO fleet_events VALUES (?,?,?,?,?,?,?,?,?,?)').run(machine, Number(seq), String(seq), 'ariaxhan/fleet-mcp#14', 'ariaxhan/fleet-mcp', '14', state, observed, observed, seq);
    };
    ev('started', '2026-01-01T00:00:00Z'); ev('done', '2026-01-02T00:00:00Z'); ev('started', '2025-01-01T00:00:00Z');
    return (await call(tokens.fleet, '/v1/fleet/list')).body.flights[0].status;
  }, 'done');
});
