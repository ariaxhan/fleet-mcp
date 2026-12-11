// Read-only deployed acceptance probe for the shared core on real personal-project documents. Never a benchmark run.
// Usage: FLEET_CORE_TOKEN=... node scripts/core-acceptance.mjs <origin> <doc-name> [out.json]
// Without a token it exits 2 and writes nothing: absent evidence is reported as UNPROVEN, never synthesized.
import { writeFileSync } from 'node:fs';
const [origin, name, out] = process.argv.slice(2);
const token = process.env.FLEET_CORE_TOKEN;
if (!origin?.startsWith('https://') || !name) throw new Error('Usage: see header');
if (!token) { console.error('FLEET_CORE_TOKEN absent: deployed acceptance UNPROVEN'); process.exit(2); }
const headers = { authorization: `Bearer ${token}` };
const get = async (path) => { const r = await fetch(origin + path, { headers, redirect: 'error' }); return { status: r.status, body: await r.json() }; };
const q = encodeURIComponent(name);
const rows = [];
const row = (id, pass, detail) => { rows.push({ id, pass: !!pass, detail }); };
const version = await (await fetch(`${origin}/version`)).json();
const cur = await get(`/v1/docs/get?name=${q}`);
row('store_read', cur.status === 200 && cur.body.meta?.content_hash?.length === 64, { status: cur.status, version: cur.body.current_version });
const hist = await get(`/v1/docs/history?name=${q}`);
row('version_registry', hist.status === 200 && hist.body.versions?.length >= 1, { versions: hist.body.versions?.length });
if ((hist.body.versions?.length ?? 0) >= 2) {
  const d = await get(`/v1/docs/get?name=${q}&since_version=1`);
  row('delta_engine', d.status === 200 && (d.body.delta || d.body.body), { has_delta: !!d.body.delta });
}
const strong = await get(`/v1/docs/get?name=${q}&consistency=strong`);
row('strong_read_bypasses_copies', strong.body.meta?.cache_status === 'bypass', { cache_status: strong.body.meta?.cache_status });
const unmet = await get(`/v1/docs/get?name=${q}&max_age_s=0`);
row('freshness_enforced', unmet.status === 409 && unmet.body.error === 'freshness_unmet', { status: unmet.status });
const boot = await get('/v1/changes');
const next = await get(`/v1/changes?cursor=${encodeURIComponent(boot.body.next_cursor)}`);
row('change_feed', boot.body.bootstrap === true && next.body.unchanged === true, { resources: boot.body.resources?.length });
const bad = await fetch(`${origin}/v1/docs/get?name=${q}`, { redirect: 'error' });
row('auth_required', bad.status === 401, { status: bad.status });
const result = { origin, name, build: version.commit, stage: version.stage, at: new Date().toISOString(), rows, all_pass: rows.every(r => r.pass) };
if (out) writeFileSync(out, JSON.stringify(result, null, 2) + '\n');
console.log(JSON.stringify(result, null, 2));
process.exitCode = result.all_pass ? 0 : 1;
