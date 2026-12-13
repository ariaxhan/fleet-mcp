import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { WaitHub } from '../src/wait';

test('job wait reads durable scoped state and survives hub restart', async () => {
  const h = await setup();
  const machine = 'm_' + 'b'.repeat(32), id = crypto.randomUUID(), at = new Date().toISOString();
  h.db.prepare("INSERT INTO machines VALUES (?, 'unused', 'personal', 'personal-docs', ?, NULL)").run(machine, at);
  h.db.prepare(`INSERT INTO connector_jobs (job_id,tenant_id,namespace_id,machine_id,kind,params_json,status,attempts,max_attempts,expires_at,created_at,updated_at)
    VALUES (?,'personal','personal-docs',?,'checkout_state',?,'queued',0,3,'2099-01-01',?,?)`).run(id,machine,JSON.stringify({repo:'ariaxhan/fleet-mcp'}),at,at);
  const values = new Map();
  const storage = { get: async (k:string) => values.get(k), put: async (k:string,v:any) => { values.set(k,structuredClone(v)); },
    delete: async (k:string) => values.delete(k), list: async () => values, setAlarm: async () => {} } as unknown as DurableObjectStorage;
  let hub = new WaitHub(storage,h.env);
  h.env.FLEET_WAIT = { idFromName:()=>'', get:()=>({fetch:(u:string,i:any)=>hub.fetch(new Request(u,i))}) } as any;
  const first = await h.call(h.tokens.fleet,'/v1/fleet/wait',{condition:{job_id:id,state:'done'},timeout_s:0});
  assert.equal(first.status,200);
  assert.equal(first.body.met,false);
  h.db.prepare("UPDATE connector_jobs SET status='done', source_observed_at=? WHERE job_id=?").run(at,id);
  h.db.prepare("UPDATE connector_jobs SET status='failed' WHERE job_id=?").run(id);
  hub = new WaitHub(storage,h.env);
  const resumed = await h.call(h.tokens.fleet,'/v1/fleet/wait',{wait_id:first.body.wait_id,timeout_s:0});
  assert.equal(resumed.body.met,true);
  assert.equal(resumed.body.final_state.status,'done');
  assert.equal(resumed.body.final_state.job_id,id);
  h.db.prepare('UPDATE machines SET revoked_at=?').run(at);
  assert.equal((await h.call(h.tokens.fleet,'/v1/fleet/wait',{condition:{job_id:id,state:'done'},timeout_s:0})).status,404);
});
