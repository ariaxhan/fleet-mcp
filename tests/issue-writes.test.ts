import {test} from 'node:test';
import assert from 'node:assert/strict';
import {setup} from './harness';
import {issueComment} from '../src/issue-writes';
import {connector} from '../src/issues';
const caller={...connector,tokenId:'commenter',capabilities:['issue:comment']};
const input={repo:'ariaxhan/fleet-mcp',number:21,body:'synthetic test comment',idempotency_key:'comment-key-0001'};

test('comment writes replay, reject mismatched keys and enforce capability and repository boundaries',async()=>{
  const {env,db}=await setup();env.GITHUB_TOKEN='fixture';
  db.prepare("INSERT INTO issue_heads VALUES ('personal','personal-docs','ariaxhan/fleet-mcp',21,1,0,'2026-01-01',0)").run();
  db.prepare("INSERT INTO issue_coverage VALUES ('personal','personal-docs','ariaxhan/fleet-mcp','2026-01-01','2026-01-01')").run();
  const old=globalThis.fetch;let posts=0;
  globalThis.fetch=async(_url,init)=>{assert.equal(init?.method,'POST');posts++;return Response.json({id:1,html_url:'https://github.com/ariaxhan/fleet-mcp/issues/21#issuecomment-1'});};
  try {
    const first=await issueComment(env,caller,input,new Date());assert.equal(first.status,201);
    assert.equal((db.prepare('SELECT invalidated FROM issue_heads').get() as any).invalidated,1);
    assert.equal((db.prepare('SELECT reconciled_at FROM issue_coverage').get() as any).reconciled_at,'1970-01-01T00:00:00Z');
    const retry=await issueComment(env,caller,input,new Date());assert.equal(retry.body.replayed,true);assert.equal(posts,1);
    await assert.rejects(issueComment(env,caller,{...input,body:'different'},new Date()),{code:'idempotency_conflict'});
    await assert.rejects(issueComment(env,{...caller,capabilities:[]},input,new Date()),{code:'forbidden'});
    await assert.rejects(issueComment(env,caller,{...input,repo:'synthetic/excluded'},new Date()),{code:'source_not_allowlisted'});
    assert.equal(posts,1);
  }finally{globalThis.fetch=old;}
});

test('accepted POST with lost response recovers via marker without a second POST',async()=>{
  const {env}=await setup();env.GITHUB_TOKEN='fixture';
  const old=globalThis.fetch;let posts=0,stored='';
  globalThis.fetch=async(_url,init)=>{
    if(init?.method==='POST'){posts++;stored=JSON.parse(String(init.body)).body;throw new Error('response lost');}
    return Response.json([{id:2,html_url:'https://github.com/ariaxhan/fleet-mcp/issues/21#issuecomment-2',body:stored}]);
  };
  try {
    await assert.rejects(issueComment(env,caller,input,new Date()),{code:'comment_write_uncertain'});
    assert.equal((await issueComment(env,caller,input,new Date())).body.comment_id,2);assert.equal(posts,1);
  }finally{globalThis.fetch=old;}
});

test('concurrent and uncertain retries never duplicate an in-flight POST',async()=>{
  const {env}=await setup();env.GITHUB_TOKEN='fixture';
  const old=globalThis.fetch;let posts=0;let release!:()=>void,started!:()=>void;
  const waiting=new Promise<void>(r=>{release=r;}),begun=new Promise<void>(r=>{started=r;});
  globalThis.fetch=async(_url,init)=>{
    if(init?.method==='POST'){posts++;started();await waiting;return Response.json({id:3,html_url:'https://github.com/ariaxhan/fleet-mcp/issues/21#issuecomment-3'});}
    return Response.json([]);
  };
  try {
    const first=issueComment(env,caller,input,new Date());await begun;
    await assert.rejects(issueComment(env,caller,input,new Date()),{code:'comment_write_pending'});
    release();await first;assert.equal(posts,1);
  }finally{release();globalThis.fetch=old;}
});

test('comment destination requires both personal allowlist and caller repo permission',async()=>{
  const {env}=await setup();env.GITHUB_TOKEN='fixture';
  const old=globalThis.fetch;let posts=0;
  globalThis.fetch=async(url,init)=>{
    assert.equal(String(url),'https://api.github.com/repos/ariaxhan/kernel-claude/issues/21/comments');
    assert.equal(init?.method,'POST');posts++;
    return Response.json({id:4,html_url:'https://github.com/ariaxhan/kernel-claude/issues/21#issuecomment-4'});
  };
  try {
    const destination={...input,repo:'ariaxhan/kernel-claude'};
    await assert.rejects(issueComment(env,caller,destination,new Date()),{code:'source_not_allowlisted'});
    const scoped={...caller,sourceRepos:['ariaxhan/kernel-claude']};
    assert.equal((await issueComment(env,scoped,destination,new Date())).body.repo,'ariaxhan/kernel-claude');
    await assert.rejects(issueComment(env,{...scoped,sourceRepos:['synthetic/excluded']},{...input,repo:'synthetic/excluded'},new Date()),{code:'source_not_allowlisted'});
    assert.equal(posts,1);
  }finally{globalThis.fetch=old;}
});
