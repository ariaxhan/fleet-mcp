// Real local workerd HTTP acceptance, isolated D1/R2/KV and synthetic identities. No deployment.
// Usage: node scripts/control-plane-proof.mjs [receipt.json]
import { mkdtempSync, writeFileSync, readFileSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { resolve, join } from 'node:path';
import { spawn, execFileSync } from 'node:child_process';
import { randomBytes, createHmac, createHash } from 'node:crypto';
import assert from 'node:assert/strict';
const root=resolve('.'), dir=mkdtempSync(join(tmpdir(),'fleet-control-proof-'));
const bin=resolve('node_modules/.bin/wrangler'), config=join(dir,'wrangler.json');
const key=randomBytes(32).toString('hex'), id=randomBytes(16).toString('hex');
const token=`fmt_${id}.${randomBytes(32).toString('base64url')}`;
const verifier=createHmac('sha256',key).update(token).digest('hex');
const caps=['admin','auth:manage','context:read','context:publish','audit:read','recall:sync','connector:sync','connector:github','issue:read'];
writeFileSync(config,JSON.stringify({name:'fleet-control-proof',main:join(root,'src/index.ts'),compatibility_date:'2026-11-22',compatibility_flags:['nodejs_compat'],
  vars:{ENVIRONMENT:'local-proof',TOKEN_HMAC_KEY:key},d1_databases:[{binding:'DB',database_name:'proof',database_id:'00000000-0000-0000-0000-000000000001',migrations_dir:join(root,'migrations')}],
  kv_namespaces:[{binding:'CACHE',id:'00000000000000000000000000000001'}],r2_buckets:[{binding:'BLOBS',bucket_name:'proof'}]}));
const cli=(...a)=>execFileSync(bin,[...a,'--config',config,'--persist-to',join(dir,'state')],{encoding:'utf8',env:{...process.env,WRANGLER_SEND_METRICS:'false'}});
const rows=[], at=new Date().toISOString(), origin='http://127.0.0.1:19826';
let server;
try {
 cli('d1','migrations','apply','proof','--local');
 const q=s=>`'${s.replaceAll("'","''")}'`;
 const classes=['repo','document','exemplar','source_path','lesson_collection','source_db','upload','artifact','checkpoint','session','url','deployment','deployment_project','resource','browser_profile','benchmark_run','fixture_manifest'];
 const ids=Object.fromEntries(classes.map(k=>[k,k==='repo'?'ariaxhan/fleet-mcp':k==='url'?'https://example.com/personal':k==='document'?'ariaxhan/fleet-mcp/PRD.md':k==='source_path'?'ariaxhan/fleet-mcp/PRD.md':`fixture-${k}`]));
 const seed=[`INSERT INTO tokens VALUES (${q(id)},${q(verifier)},1,'proof-admin','personal','personal-docs',${q(JSON.stringify(caps))},'["ariaxhan/fleet-mcp"]','proof',${q(at)},'2099-01-01T00:00:00Z',NULL)`];
 for(const k of classes) seed.push(`INSERT INTO resource_allowlist VALUES ('personal','personal-docs','proof-admin',${q(k)},${q(ids[k])},'{}','proof','initial_seed',${q(at)})`);
 const sql=join(dir,'seed.sql');writeFileSync(sql,seed.join(';')+';'); cli('d1','execute','proof','--local','--file',sql);
 server=spawn(bin,['dev','--config',config,'--persist-to',join(dir,'state'),'--port','19826','--ip','127.0.0.1','--log-level','error'],{stdio:['ignore','pipe','pipe'],env:{...process.env,WRANGLER_SEND_METRICS:'false'}});
 let diagnostic='';server.stdout.on('data',b=>{diagnostic+=b;});server.stderr.on('data',b=>{diagnostic+=b;});
 for(let n=0;;n++){try{await fetch(origin+'/health');break;}catch{if(n===1199||server.exitCode!==null)throw Error('workerd readiness failed: '+diagnostic);await new Promise(r=>setTimeout(r,100));}}
 async function call(path,body,credential=token){const r=await fetch(origin+path,{method:body?'POST':'GET',headers:{authorization:`Bearer ${credential}`,'content-type':'application/json'},body:body?JSON.stringify(body):undefined});return {status:r.status,body:await r.json()};}
 const check=(name,actual,expected)=>{assert.deepEqual(actual,expected,name);rows.push({name,pass:true});};
 const issue={principal_id:'proof-reviewer',capabilities:['context:read'],source_repos:['ariaxhan/fleet-mcp'],reason:'issue',idempotency_key:crypto.randomUUID()};
 const issued=await call('/admin/tokens/issue',issue);check('token_issue',issued.status,201);
 const retry=await call('/admin/tokens/issue',issue);check('secret_once',retry.body.token,undefined);
 check('token_lookup',(await call('/admin/tokens/get?token_id='+issued.body.token_id)).body.token_id,issued.body.token_id);
 const sha=execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
 const pub=await call('/v1/docs/publish',{body:readFileSync('PRD.md','utf8'),change_note:'local control-plane acceptance',source:{repo:'ariaxhan/fleet-mcp',commit:sha,path:'PRD.md'},source_observed_at:at,idempotency_key:crypto.randomUUID()});check('personal_doc_publish',pub.status,201);
 for(const k of classes){const grant={principal_id:'proof-reviewer',resource_class:k,resource_id:ids[k],reason_code:'fixture_grant',idempotency_key:crypto.randomUUID()};
  check('allowlist_add_'+k,(await call('/admin/allowlist/add',grant)).status,200);
 }
 const path='/v1/docs/get?name='+encodeURIComponent(ids.document)+'&allow_stale=true';
 check('authorized_personal_doc',(await call(path,undefined,issued.body.token)).status,200);
 check('allowlist_remove',(await call('/admin/allowlist/remove',{principal_id:'proof-reviewer',resource_class:'document',resource_id:ids.document,reason_code:'fixture_remove',idempotency_key:crypto.randomUUID()})).status,200);
 check('history_denied_after_remove',(await call(path+'&version=1',undefined,issued.body.token)).status,404);
 const rotated=await call('/admin/tokens/rotate',{token_id:issued.body.token_id,overlap_s:0,reason:'rotation',idempotency_key:crypto.randomUUID()});check('rotate',rotated.status,201);
 check('predecessor_expired',(await call(path,undefined,issued.body.token)).status,401);
 check('revoke',(await call('/admin/tokens/revoke',{token_id:rotated.body.token_id,reason:'retired',idempotency_key:crypto.randomUUID()})).status,200);
 check('revocation_effective',(await call(path,undefined,rotated.body.token)).status,401);
 for(const k of classes)check('allowlist_remove_'+k,(await call('/admin/allowlist/remove',{principal_id:'proof-reviewer',resource_class:k,resource_id:ids[k],reason_code:'fixture_remove',idempotency_key:crypto.randomUUID()})).status,200);
 check('allowlist_empty',(await call('/admin/allowlist/list?principal_id=proof-reviewer')).body.entries.length,0);
 const coverage=await call('/admin/sync/coverage?target=github');check('github_coverage_report',coverage.status,200);check('missing_coverage_partial',coverage.body.coverage,'partial');
 const sync=await call('/admin/sync/run?target=agentdb',{idempotency_key:crypto.randomUUID()});check('agentdb_reconcile',sync.status,200);check('no_fabricated_cursor',sync.body.advanced,false);
 const audit=await call('/admin/audit?limit=100');check('audit_read',audit.status,200);
 check('audit_no_secrets',JSON.stringify(audit.body).includes(issued.body.token)||JSON.stringify(audit.body).includes(rotated.body.token),false);
 const digest=createHash('sha256');for(const folder of ['src','migrations'])for(const name of readdirSync(folder).sort()){digest.update(folder+'/'+name+'\0');digest.update(readFileSync(folder+'/'+name));}
 const receipt={source_tree_sha256:digest.digest('hex'),surface:'local workerd HTTP, real SQLite D1 and R2/KV bindings',at,baseline_commit:sha,rows,pass:true,production_deployed:false};
 const output=process.argv[2];if(output)writeFileSync(output,JSON.stringify(receipt,null,2)+'\n');console.log(JSON.stringify(receipt,null,2));
} finally {
 if(server&&server.exitCode===null){server.kill('SIGTERM');await new Promise(r=>server.once('exit',r));}
 rmSync(dir,{recursive:true,force:true});
}
