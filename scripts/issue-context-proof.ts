import assert from 'node:assert/strict';
import { writeFileSync } from 'node:fs';
import { setup } from '../tests/harness';
import { issueGet, connector, githubWebhook } from '../src/issues';
import { pullGet, pullList, reconcilePulls } from '../src/pulls';
import { hmacHex } from '../src/auth';

// Functional read-only acceptance using real personal GitHub data, never a benchmark.
// Run: npx tsx scripts/issue-context-proof.ts docs/issues/real-data.json
const {env,db,tokens,call}=await setup();
env.GITHUB_TOKEN=process.env.GH_TOKEN;
env.GITHUB_WEBHOOK_SECRET=crypto.randomUUID();
const repo='ariaxhan/fleet-mcp';
const receipt:any={purpose:'functional acceptance, not benchmark',observed_at:new Date().toISOString(),checks:[]};
try {
 const p=new URLSearchParams({repo,number:'21',consistency:'validated'});
 const issue:any=await call(tokens.agent,'/v1/issues/get?'+p);
 assert.equal(issue.status,200);assert.equal(issue.body.number,21);
 const cached:any=await issueGet(env,connector,new URLSearchParams({repo,number:'21'}),new Date());
 assert.equal(cached.body.meta.cache_status,'hit');
 assert.equal(db.prepare('SELECT count(*) n FROM issue_snapshots').get()!.n,1);
 receipt.checks.push({name:'real_issue_durable_read_and_cache',number:21,version:issue.body.version,meta:issue.body.meta});
 const raw=JSON.stringify({repository:{full_name:repo},issue:{number:21}});
 const webhook=await githubWebhook(new Request('https://fixture/webhooks/github',{method:'POST',body:raw,headers:{'x-github-event':'issues','x-hub-signature-256':'sha256='+await hmacHex(env.GITHUB_WEBHOOK_SECRET,raw)}}),env);
 assert.equal(webhook.status,200);
 receipt.checks.push({name:'signed_webhook_revalidation_real_issue',status:webhook.status});
 await reconcilePulls(env,connector,repo);
 const list:any=await pullList(env,connector,new URLSearchParams({repo,state:'all'}),new Date());
 receipt.checks.push({name:'real_repo_PR_sweep',repo,total_count:list.body.total_count,coverage:list.body.coverage});
 const prRepo='ariaxhan/nexus-office',number=1567;
 const prCaller={...connector,sourceRepos:[prRepo]};
 const pr:any={body:(await pullGet(env,prCaller,new URLSearchParams({repo:prRepo,number:String(number)}),new Date())).body};assert.match(pr.body.head_sha,/^[a-f0-9]{40}$/);
 assert.ok(Array.isArray(pr.body.changed_files));assert.ok(Array.isArray(pr.body.checks));
 receipt.checks.push({name:'real_PR_snapshot',repo:prRepo,number,head_sha:pr.body.head_sha,files:pr.body.changed_files.length,reviews:pr.body.review_decisions.length,checks:pr.body.checks.length,meta:pr.body.meta});
 const unchanged:any=await pullGet(env,prCaller,new URLSearchParams({repo:prRepo,number:String(number),since_version:String(pr.body.version)}),new Date());
 assert.equal(unchanged.body.unchanged,true);
 receipt.pass=true;
} finally {
 db.close();writeFileSync(process.argv[2]??'artifacts/issue-context-real-data.json',JSON.stringify(receipt,null,2)+'\n');
}
