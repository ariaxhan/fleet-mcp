// Real Worker HTTP acceptance using only this repo's runner events and checkout.
// Usage: node scripts/fleet-status-local.mjs [receipt.json]
// No deployment, owner credentials, benchmark arm, or production write occurs.
import { spawn, execFileSync } from 'node:child_process';
import { createHmac, generateKeyPairSync, randomBytes } from 'node:crypto';
import { mkdtempSync, writeFileSync, rmSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import assert from 'node:assert/strict';
import { collectFleetEvents, checkoutState, runJob, signedFetch } from '../sidecar/fleet-sidecar.mjs';
const output = process.argv[2] ?? 'artifacts/fleet-status-local.json';
const dir = mkdtempSync(join(tmpdir(),'fleet-status-'));
const wrangler = 'node_modules/.bin/wrangler';
const key = randomBytes(32).toString('hex'), id = randomBytes(16).toString('hex');
const token = `fmt_${id}.${randomBytes(32).toString('base64url')}`;
const verifier = createHmac('sha256',key).update(token).digest('hex');
const machine = 'm_'+randomBytes(16).toString('hex');
const { publicKey,privateKey } = generateKeyPairSync('ed25519');
const pub = publicKey.export({format:'der',type:'spki'}).subarray(12).toString('base64url');
const q = x => "'"+String(x).replaceAll("'","''")+"'";
const now = new Date().toISOString();
const receipt = { purpose:'functional HTTP acceptance, not a benchmark', at:now, checks:[] };
const cli = args => execFileSync(wrangler,args,{encoding:'utf8',stdio:['ignore','pipe','pipe']});
let server, log='';
try {
  cli(['d1','migrations','apply','fleet-mcp-staging','--env','staging','--local','--persist-to',dir]);
  const seed = `INSERT INTO tokens VALUES (${q(id)},${q(verifier)},1,'fleet-local','personal','personal-docs',
    '["fleet:read","fleet:write","preflight:probe"]','["ariaxhan/fleet-mcp"]','local-acceptance',${q(now)},'2099-01-01',NULL);
    INSERT INTO machines VALUES (${q(machine)},${q(pub)},'personal','personal-docs',${q(now)},NULL);
    INSERT INTO preflight_accounts VALUES ('local','fleet-local','personal','personal-docs',${q(machine)},'default');`;
  const sqlPath = join(dir,'seed.sql'); writeFileSync(sqlPath,seed);
  cli(['d1','execute','fleet-mcp-staging','--env','staging','--local','--persist-to',dir,'--file',sqlPath]);
  server = spawn(wrangler,['dev','--env','staging','--local','--port','8799','--persist-to',dir,'--var',`TOKEN_HMAC_KEY:${key}`],{stdio:['ignore','pipe','pipe']});
  await new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(Error('Worker startup deadline')),60000);
    const read=b=>{ log+=b; if(log.includes('Ready on')){clearTimeout(timer);resolve();} };
    server.stdout.on('data',read);server.stderr.on('data',read);
    server.once('exit',code=>{clearTimeout(timer);reject(Error('Worker exited '+code));});
  });
  const origin='http://127.0.0.1:8799';
  const cfg={origin,machine_id:machine,checkouts:{'ariaxhan/fleet-mcp':process.cwd()}};
  const signed=(method,path,payload)=>signedFetch(cfg,privateKey,method,path,payload);
  const call=async(path,body)=>{
    const r=await fetch(origin+path,{method:body?'POST':'GET',headers:{authorization:`Bearer ${token}`,'content-type':'application/json'},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(30000)});
    const data=await r.json();assert.equal(r.status,200,JSON.stringify(data));return data;
  };
  const runner=process.env.FLEET_RUNNER_DB??'/Users/slowember/Library/Application Support/runner/runner.sqlite';
  const {events}=collectFleetEvents(runner,['ariaxhan/fleet-mcp'],Date.now()/1000);
  assert.ok(events.length,'real personal runner events required');
  let seq=0;
  const push=records=>signed('POST','/ingest/fleet',{sidecar_version:'acceptance',records:records.map(r=>({...r,seq:++seq})),heartbeat:{last_seq:seq,outbox_depth:0,dropped_for_boundary:0}});
  await push([...events,checkoutState(process.cwd(),'ariaxhan/fleet-mcp',['ariaxhan/fleet-mcp'],'fleet-mcp')]);
  const flights=await call('/v1/fleet/list');
  assert.ok(flights.flights.some(f=>events.some(e=>e.task_id===f.task_ref&&e.observed_at===f.source_observed_at)));
  receipt.checks.push({name:'real_sidecar_flights',pass:true,events:events.length,flight:flights.flights[0]});
  const queued=await fetch(origin+'/v1/connector/jobs',{method:'POST',headers:{authorization:`Bearer ${token}`,'content-type':'application/json'},body:JSON.stringify({kind:'checkout_state',params:{repo:'ariaxhan/fleet-mcp'}})}).then(r=>r.json());
  assert.ok(queued.job_id);
  const registration=await call('/v1/fleet/wait',{condition:{job_id:queued.job_id,state:'done'},timeout_s:0});
  const registration2=await call('/v1/fleet/wait',{condition:{job_id:queued.job_id,state:'done'},timeout_s:0});
  const pending2=call('/v1/fleet/wait',{wait_id:registration2.wait_id,timeout_s:20});
  const pending=call('/v1/fleet/wait',{wait_id:registration.wait_id,timeout_s:20});
  const work=await signed('GET','/connector/work');assert.equal(work.job.job_id,queued.job_id);
  const records=[];
  const result=await runJob(work.job,{cfg,repos:['ariaxhan/fleet-mcp'],record:r=>records.push(r),dir});
  await push(records);await signed('POST','/connector/result',result);
  const met2=await pending2;assert.equal(met2.met,true);assert.notEqual(met2.wait_id,registration.wait_id);
  const met=await pending;assert.equal(met.met,true);assert.equal(met.final_state.status,'done');
  const resumed=await call('/v1/fleet/wait',{wait_id:registration.wait_id,timeout_s:0});assert.equal(resumed.met,true);
  const jobs=await call('/v1/fleet/jobs');assert.equal(jobs.jobs.find(j=>j.job_id===queued.job_id).source_observed_at,result.observed_at);
  const status=await call('/v1/fleet/status');assert.ok(status.jobs.some(j=>j.job_id===queued.job_id));
  receipt.checks.push({name:'durable_job_fanout_and_resume',pass:true,result:met});
  const local=await call('/v1/fleet/preflight',{account:'local',needs:['checkout:fleet-mcp']});
  assert.equal(local.go,false);const localWork=await signed('GET','/connector/work');
  const observations=[];
  const localResult=await runJob(localWork.job,{cfg,repos:['ariaxhan/fleet-mcp'],record:r=>observations.push(r),dir});
  await push(observations);await signed('POST','/connector/result',localResult);
  const preflight=await call('/v1/fleet/preflight',{account:'local',needs:['server','checkout:fleet-mcp'],job_ids:{'checkout:fleet-mcp':localWork.job.job_id}});
  assert.equal(preflight.go,true);
  const unknown=await call('/v1/fleet/preflight',{account:'local',needs:['server','unsupported-local']});
  assert.deepEqual(unknown.blocked_needs,['unsupported-local']);
  assert.equal((await call('/v1/fleet/preflight',{account:'local',needs:['server']})).go,true);
  receipt.checks.push({name:'preflight_server_local_split',pass:true,preflight,unknown});
  receipt.pass=true;
} catch(e) {receipt.error=e.message;process.exitCode=1;}
finally {
  if(server && server.exitCode===null){const stopped=new Promise(r=>server.once('exit',r));server.kill('SIGTERM');await stopped;}
  mkdirSync(dirname(output),{recursive:true});
  writeFileSync(output,JSON.stringify(receipt,null,2)+'\n');
  rmSync(dir,{recursive:true,force:true});
  console.log(JSON.stringify({receipt:output,pass:receipt.pass??false,error:receipt.error}));
}
