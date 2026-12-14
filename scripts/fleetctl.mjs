// Thin admin client. FLEET_ADMIN_TOKEN comes from the caller's secret store, never an argument.
// Usage: node scripts/fleetctl.mjs <https-origin> <token|allowlist|sync|audit|oauth> <action> [JSON body or query]
const [origin, area, action, raw = '{}'] = process.argv.slice(2);
const origins = ['https://mcp.ariaxhan.com', 'https://staging-mcp.ariaxhan.com',
  'https://fleet-mcp.ariaxhan.workers.dev', 'https://fleet-mcp-staging.ariaxhan.workers.dev'];
if (!origins.includes(origin) || !process.env.FLEET_ADMIN_TOKEN) throw Error('Allowed origin and FLEET_ADMIN_TOKEN required');
const paths = { token: ['issue','rotate','revoke','get'], allowlist:['add','remove','list'], sync:['run','coverage'], audit:['read'], oauth:['arm'] };
if (!paths[area]?.includes(action)) throw Error('Unknown admin operation');
const input = JSON.parse(raw), read = ['get','list','coverage','read'].includes(action);
const path = area === 'audit' ? '/admin/audit' : `/admin/${area === 'token' ? 'tokens' : area}/${action}`;
const query = new URLSearchParams(read ? input : area === 'sync' ? {target:input.target} : {});
if (!read) { input.idempotency_key ??= crypto.randomUUID(); delete input.target; }
const r = await fetch(`${origin}${path}?${query}`, {method:read ? 'GET' : 'POST', redirect:'error',
  headers:{authorization:`Bearer ${process.env.FLEET_ADMIN_TOKEN}`, 'content-type':'application/json'},
  body:read ? undefined : JSON.stringify(input)});
const body = await r.json();
if (!r.ok) { console.error(JSON.stringify({status:r.status,error:body.error})); process.exitCode=1; }
else process.stdout.write(JSON.stringify(body)+'\n'); // Issuance is the sole once-only credential display.
