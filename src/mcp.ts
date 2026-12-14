import type { Env } from './handler';
import { authenticate, type Caller } from './auth';
import { challengeHeader } from './oauth';

// Bounded Streamable HTTP spike. Durable sessions isolate concurrent client request IDs.
// Reconnect resumes application wait_id; SSE event replay remains unsupported.
export const MCP_PROTOCOL = '2025-06-18';
type Dispatch = (request: Request, env: Env) => Promise<Response>;
type Props = Record<string, { type: string | string[]; description?: string; properties?: unknown; items?: unknown; enum?: string[] }>;
const string = { type: 'string' }, number = { type: 'number' }, boolean = { type: 'boolean' };
const tool = (name: string, path: string, capability: string, properties: Props, required: string[] = [], post = false) =>
  ({ name, path, capability, post, description: `Personal-project ${name}. Uses the protected HTTP route and its authorization, freshness and audit rules.`,
    annotations: {readOnlyHint:!post||name==='fleet_wait_for',destructiveHint:false,idempotentHint:!post||name==='issue_comment',openWorldHint:false},
    inputSchema: { type: 'object', properties, required, additionalProperties: false } });
const freshness = { max_age_s: number, allow_stale: boolean, consistency: string };
export const MCP_TOOLS = [
  tool('exemplar_get_doc','/v1/docs/get','context:read',{name:string,path:string,version:number,since_version:number,...freshness}),
  tool('doc_what_changed','/v1/docs/diff','context:read',{name:string,path:string,since_version:number},['since_version']),
  tool('exemplar_get','/v1/exemplars/get','context:read',{name:string,version:number,since_version:number,...freshness},['name']),
  tool('exemplar_list','/v1/exemplars/list','context:read',{prefix:string,limit:number}),
  tool('exemplar_what_changed','/v1/exemplars/diff','context:read',{name:string,since_version:number},['name','since_version']),
  tool('exemplar_list_docs','/v1/docs/list','context:read',{prefix:string,limit:number}),
  tool('ref_publish','/v1/refs/publish','context:publish',{kind:{type:'string',enum:['doc','exemplar']},name:string,path:string,body:string,base_version:number,change_note:string,source:{type:'object'},source_observed_at:string,idempotency_key:string},['kind','body','change_note','source','source_observed_at','idempotency_key'],true),
  tool('brief_create','/v1/briefs/create','brief:write',{id:string,goal:string,inputs:{type:'array'},acceptance:{type:'array'},constraints:{type:'array'},source_ref:string,source_repo:string,source:{type:'object'},source_observed_at:string,idempotency_key:string},['goal','inputs','acceptance','idempotency_key'],true),
  tool('brief_revise','/v1/briefs/revise','brief:write',{brief_id:string,base_version:number,changes:{type:'object'},change_note:string,idempotency_key:string},['brief_id','base_version','changes','change_note','idempotency_key'],true),
  tool('brief_record_run','/v1/briefs/run','brief:record',{brief_id:string,brief_version:number,outcome:string,summary:string,duration_s:number,worker:string,lesson_ids:{type:'array'},bench_session:string,idempotency_key:string},['brief_id','brief_version','outcome','summary','duration_s','idempotency_key'],true),
  tool('brief_get','/v1/briefs/get','brief:read',{id:string,version:number,since_version:number,include_runs:boolean},['id']),
  tool('brief_list','/v1/briefs/list','brief:read',{state:string,source_ref:string,limit:number,cursor:string}),
  tool('brief_get_run','/v1/briefs/run/get','brief:read',{id:string,n:number},['id','n']),
  tool('issue_get','/v1/issues/get','issue:read',{repo:string,number:number,include_comments:boolean,since_version:number,...freshness},['repo','number']),
  tool('issue_list','/v1/issues/list','issue:read',{repo:string,state:string,labels:string,assignee:string,updated_since:string,limit:number,...freshness},['repo']),
  tool('issue_what_changed','/v1/issues/changes','issue:read',{repo:string,cursor:string},['repo']),
  tool('issue_comment','/v1/issues/comment','issue:comment',{repo:string,number:number,body:string,idempotency_key:string},['repo','number','body','idempotency_key'],true),
  tool('pr_get','/v1/pulls/get','issue:read',{repo:string,number:number,since_version:number,...freshness},['repo','number']),
  tool('pr_list','/v1/pulls/list','issue:read',{repo:string,state:string,head:string,base:string,limit:number,...freshness},['repo']),
  tool('recall_query','/v1/recall/query','recall:read',{query:string,kinds:string,limit:number,include_quarantined:boolean,...freshness},['query']),
  tool('recall_learn','/v1/recall/learn','recall:write',{kind:string,what:string,why:string,source:string,supersedes:string,idempotency_key:string,machine_id:string},['kind','what','why'],true),
  tool('recall_quarantine','/v1/recall/quarantine','recall:flag',{lesson_id:string,action:{type:'string',enum:['flag','quarantine','release']},reason:string,idempotency_key:string},['lesson_id','action','reason'],true),
  tool('recall_store_health','/v1/recall/health','recall:health',{...freshness}),
  tool('fleet_get_flight','/v1/fleet/get','fleet:read',{id:string},['id']),
  tool('fleet_list_flights','/v1/fleet/list','fleet:read',{state:string,limit:number}),
  tool('fleet_what_changed_since','/v1/fleet/changes','fleet:read',{cursor:string}),
  tool('fleet_get_job','/v1/fleet/job','fleet:read',{id:string},['id']),
  tool('fleet_list_jobs','/v1/fleet/jobs','fleet:read',{state:string,limit:number,cursor:string}),
  tool('fleet_preflight','/v1/fleet/preflight','preflight:probe',{account:string,needs:{type:'array',items:string},job_ids:{type:'object'}},['account','needs'],true),
  tool('fleet_wait_for','/v1/fleet/wait','fleet:read',{wait_id:string,timeout_s:number,condition:{type:'object',properties:{repo:string,flight_id:string,job_id:string,state:{type:'string',enum:['started','done','failed','blocker','stalled','preempted','retired','ended','queued','leased','unsupported','refused','unavailable']}}}},[],true),
  tool('handoff_start_attempt','/v1/handoff/attempt','handoff:write',{session:string,task:string,worker:string,idempotency_key:string},['session','task','worker','idempotency_key'],true),
  tool('handoff_save_checkpoint','/v1/handoff/checkpoint','handoff:write',{session:string,attempt_id:string,fence:number,state:{type:'object'},pins:{type:'object'},note:string,idempotency_key:string},['session','attempt_id','fence','state','idempotency_key'],true),
  tool('handoff_cancel_attempt','/v1/handoff/cancel','handoff:write',{attempt_id:string,reason:string,idempotency_key:string},['attempt_id','idempotency_key'],true),
  tool('handoff_finish_attempt','/v1/handoff/finish','handoff:write',{attempt_id:string,fence:number,outcome:string,summary:string,idempotency_key:string},['attempt_id','fence','outcome','idempotency_key'],true),
  tool('handoff_resume','/v1/handoff/resume','handoff:read',{session:string},['session']),
  tool('handoff_get_run_history','/v1/handoff/history','handoff:read',{task:string,brief_id:string}),
  tool('handoff_list_sessions','/v1/handoff/sessions','handoff:read',{state:string,limit:number}),
  tool('verify_check','/v1/verify/check','verify:check',{bytes:string,bytes_base64:string,checks:{type:'array'},identity:{type:'object'},repo:string,force:boolean,gating:boolean,...freshness},[],true),
  tool('verify_get','/v1/verify/get','verify:check',{identity:{type:['object','string'],description:'Complete identity object or identity hash string'},identity_hash:string,bytes:string,bytes_base64:string,checks:{type:'array'},force:boolean,gating:boolean,...freshness},[],true),
  tool('verify_list_checks','/v1/verify/list-checks','verify:check',{}),
  tool('verify_deploy_status','/v1/verify/deploy-status','verify:deploy',{deployment:{type:'object'},force:boolean,gating:boolean,...freshness},['deployment'],true),
  tool('verify_live_check','/v1/verify/live-check','verify:live',{deployment:{type:'object'},url:string,expected_text:string,force:boolean,gating:boolean,...freshness},['deployment','url','expected_text'],true),

];
const object = (x: unknown): x is Record<string, any> => !!x && typeof x === 'object' && !Array.isArray(x);
const reply = (value: unknown, status = 200) => Response.json(value,{status,headers:{'cache-control':'no-store'}});
const error = (id: unknown, code: number, message: string) => ({jsonrpc:'2.0',id,error:{code,message}});
const result = (id: unknown, value: unknown) => ({jsonrpc:'2.0',id,result:value});
const key = (session: string, id: unknown) => JSON.stringify([session,typeof id,id]);
const sessionScope = (c: Caller) => JSON.stringify([c.tokenId,c.principalId,c.tenantId,c.namespaceId,c.policyRevision,c.capabilities,c.sourceRepos]);
// Session TTL is a design decision, not a measured client limit.
export const MCP_SESSION_TTL_MS=1800000;
function validArgs(t: typeof MCP_TOOLS[number], args: unknown): args is Record<string, unknown> {
  if(!object(args) || t.inputSchema.required.some(k=>!(k in args))) return false;
  return Object.entries(args).every(([k,v])=> {
    const schema=t.inputSchema.properties[k];
    return schema && (Array.isArray(schema.type) ? schema.type.some(t=>t==='object' ? object(v) : typeof v===t) : schema.type==='object' ? object(v) : schema.type==='array' ? Array.isArray(v) && (!(schema.items && (schema.items as {type?:string}).type==='string') || v.every(x=>typeof x==='string')) : typeof v===schema.type)
      && (typeof v!=='number' || Number.isFinite(v));
  });
}
async function invoke(request: Request, env: Env, dispatch: Dispatch, t: typeof MCP_TOOLS[number], args: Record<string,unknown>, signal?: AbortSignal) {
  const url=new URL(t.path,request.url),headers=new Headers();
  headers.set('authorization',request.headers.get('authorization')??'');
  if(!t.post) for(const [k,v] of Object.entries(args)) url.searchParams.set(k,String(v));
  else headers.set('content-type','application/json');
  return dispatch(new Request(url,{method:t.post?'POST':'GET',headers,body:t.post?JSON.stringify(args):undefined,signal}),env);
}

/** All corpus access passes through the existing protected routes, including resources. */
export async function handleMcp(request: Request, env: Env, dispatch: Dispatch): Promise<Response> {
  const protocol=request.headers.get('mcp-protocol-version');
  if(protocol && protocol!==MCP_PROTOCOL && protocol!=='2025-03-26') return reply({error:'unsupported_protocol_version'},400);
  const origin=request.headers.get('origin');
  if(origin && origin!==new URL(request.url).origin) return reply({error:'invalid_origin'},403);
  let caller: Caller|null;
  try { caller=await authenticate(request,env,new Date()); }
  catch { return reply({error:'policy_unavailable'},503); }
  if(!caller) { const r=reply({error:'unauthorized'},401); r.headers.set('www-authenticate',challengeHeader(new URL(request.url).origin)); return r; }
  let session=request.headers.get('mcp-session-id');
  if(session) {
    try {
      const saved=await env.DB.prepare('SELECT owner_scope, expires_at FROM mcp_sessions WHERE session_id = ?').bind(session)
        .first<{owner_scope:string;expires_at:number}>();
      if(!saved||saved.owner_scope!==sessionScope(caller)||saved.expires_at<=Date.now()) return reply({error:'session_not_found'},404);
    } catch { return reply({error:'session_unavailable'},503); }
  }
  if(request.method==='DELETE') {
    if(!session) return reply({error:'session_required'},400);
    await env.DB.batch([
      env.DB.prepare('DELETE FROM mcp_sessions WHERE session_id = ?').bind(session),
      env.DB.prepare('DELETE FROM mcp_requests WHERE session_id = ?').bind(session),
    ]);
    return new Response(null,{status:200});
  }
  if(request.method!=='POST') return new Response(null,{status:405,headers:{allow:'POST, DELETE'}});
  const accept=request.headers.get('accept')??'';
  if(!accept.includes('application/json') || !accept.includes('text/event-stream')) return reply({error:'not_acceptable'},406);
  if(!request.headers.get('content-type')?.includes('application/json')) return reply({error:'unsupported_media_type'},415);
  // Design decision: bounded request bodies, not a measured platform limit.
  const text=await request.text();
  if(new TextEncoder().encode(text).byteLength>65536) return reply({error:'request_too_large'},413);
  let msg: any;
  try { msg=JSON.parse(text); } catch { return reply(error(null,-32700,'Parse error'),400); }
  if(!object(msg)||msg.jsonrpc!=='2.0'||typeof msg.method!=='string'||
    ('id' in msg && typeof msg.id!=='string' && typeof msg.id!=='number') ||
    (msg.params!==undefined&&!object(msg.params))) return reply(error(null,-32600,'Invalid Request'),400);
  if(msg.method==='initialize' && 'id' in msg) {
    if(session) return reply(error(msg.id,-32600,'Session already initialized'),400);
    session=crypto.randomUUID();
    try {
      await env.DB.prepare('DELETE FROM mcp_sessions WHERE expires_at <= ?').bind(Date.now()).run();
      await env.DB.prepare('INSERT INTO mcp_sessions (session_id, owner_scope, expires_at) VALUES (?, ?, ?)')
        .bind(session,sessionScope(caller),Date.now()+MCP_SESSION_TTL_MS).run();
    } catch { return reply({error:'session_unavailable'},503); }
    const response=reply(result(msg.id,{protocolVersion:MCP_PROTOCOL,
      capabilities:{tools:{listChanged:false},resources:{subscribe:false,listChanged:false}},
      serverInfo:{name:'fleet-mcp',version:'0.1.0'},
      instructions:'Personal-project Fleet MCP. Session-bound request IDs; reconnect fleet_wait_for using durable wait_id. Disconnect releases the current observation, not its durable wait registration.'}));
    response.headers.set('mcp-session-id',session);
    return response;
  }
  if(!session) return reply({error:'session_required'},400);
  if(!('id' in msg)) {
    if(msg.method==='notifications/cancelled') {
      try { await env.DB.prepare('UPDATE mcp_requests SET cancelled = 1 WHERE request_key = ?').bind(key(session,msg.params?.requestId)).run(); }
      catch { return reply({error:'cancellation_unavailable'},503); }
    }
    return new Response(null,{status:202});
  }
  const id=msg.id,params=msg.params??{},allowed=MCP_TOOLS.filter(t=>caller!.capabilities.includes(t.capability));
  if(msg.method==='ping') return reply(result(id,{}));
  if(msg.method==='tools/list') return reply(result(id,{tools:allowed.map(({name,description,inputSchema,annotations})=>({name,description,inputSchema,annotations}))}));
  if(msg.method==='resources/list') return reply(result(id,{resources:[]}));
  if(msg.method==='resources/templates/list') return reply(result(id,{resourceTemplates:(caller.capabilities.includes('context:read')?
    [{uriTemplate:'doc://{name}',name:'Canonical personal-project document',mimeType:'application/json'},{uriTemplate:'exemplar://{name}',name:'Personal-project exemplar',mimeType:'application/json'}]:[]).concat(caller.capabilities.includes('issue:read')?[{uriTemplate:'issue://{repo}/{number}',name:'Personal issue',mimeType:'application/json'},{uriTemplate:'pr://{repo}/{number}',name:'Personal pull request',mimeType:'application/json'}]:[]).concat(caller.capabilities.includes('brief:read')?[{uriTemplate:'brief://{id}',name:'Personal brief',mimeType:'application/json'},{uriTemplate:'run://{brief-id}/{n}',name:'Brief run',mimeType:'application/json'}]:[]).concat(caller.capabilities.includes('fleet:read')?[{uriTemplate:'flight://{id}',name:'Personal-project flight',mimeType:'application/json'},{uriTemplate:'job://{id}',name:'Personal-project job',mimeType:'application/json'}]:[]).concat(caller.capabilities.includes('verify:check')?[{uriTemplate:'verification://{identity_hash}',name:'Exact verification computation',mimeType:'application/json'}]:[])}));
  if(msg.method==='resources/read' && typeof params.uri==='string' && params.uri.startsWith('verification://')) {
    const hash=params.uri.slice('verification://'.length);
    const t=allowed.find(t=>t.name==='verify_get');
    if(!t || !/^[a-f0-9]{64}$/.test(hash)) return reply(error(id,-32602,'Unsupported resource'));
    const response=await invoke(request,env,dispatch,t,{identity_hash:hash});
    if(!response.ok) return reply(error(id,-32002,`Resource read failed (${response.status})`));
    return reply(result(id,{contents:[{uri:params.uri,mimeType:'application/json',text:await response.text()}]}));
  }

  if(msg.method==='resources/read') {
    if(typeof params.uri!=='string') return reply(error(id,-32602,'Unsupported resource'));
    let selected:typeof MCP_TOOLS[number]|undefined,args:Record<string,unknown>;
    if(/^(doc|exemplar):\/\//.test(params.uri)&&caller.capabilities.includes('context:read')) {
      const match=/^(doc|exemplar):\/\/(.+?)(?:#([1-9]\d*))?$/.exec(params.uri);
      if (!match) return reply(error(id,-32602,'Invalid resource URI'));
      try { args={name:decodeURIComponent(match[2]),...(match[3]?{version:Number(match[3])}:{})}; } catch { return reply(error(id,-32602,'Invalid resource URI')); }
      selected=MCP_TOOLS.find(t=>t.name===(match[1]==='doc'?'exemplar_get_doc':'exemplar_get'));
    } else if (/^(brief|run):\/\//.test(params.uri)&&caller.capabilities.includes('brief:read')) {
      const match=/^(brief|run):\/\/([\w.-]+)(?:\/([1-9]\d*))?(?:#([1-9]\d*))?$/.exec(params.uri);
      if (!match || (match[1]==='run'&&!match[3]) || (match[1]==='brief'&&match[3]) || (match[1]==='run'&&match[4])) return reply(error(id,-32602,'Invalid resource URI'));
      args={id:match[2],...(match[3]?{n:Number(match[3])}:{}),...(match[4]?{version:Number(match[4])}:{})};
      selected=MCP_TOOLS.find(t=>t.name===(match[1]==='run'?'brief_get_run':'brief_get'));
    } else if (/^(flight|job):\/\//.test(params.uri)&&caller.capabilities.includes('fleet:read')) {
      const match=/^(flight|job):\/\/(.+)$/.exec(params.uri);
      if(!match) return reply(error(id,-32602,'Unsupported resource'));
      selected=MCP_TOOLS.find(t=>t.name===(match[1]==='flight'?'fleet_get_flight':'fleet_get_job'));
      try { args={id:decodeURIComponent(match[2])}; } catch { return reply(error(id,-32602,'Invalid resource URI')); }
    } else {
      const match=/^(issue|pr):\/\/([^/]+\/[^/]+)\/([1-9]\d{0,8})$/.exec(params.uri);
      if(!match||!caller.capabilities.includes('issue:read')) return reply(error(id,-32602,'Unsupported resource'));
      selected=MCP_TOOLS.find(t=>t.name===(match[1]==='issue'?'issue_get':'pr_get'));
      args={repo:match[2],number:Number(match[3])};
    }
    const response=await invoke(request,env,dispatch,selected!,args!);
    if(!response.ok) return reply(error(id,-32002,`Resource read failed (${response.status})`));
    return reply(result(id,{contents:[{uri:params.uri,mimeType:'application/json',text:await response.text()}]}));
  }
  if(msg.method!=='tools/call') return reply(error(id,-32601,'Method not found'));
  const t=allowed.find(t=>t.name===params.name),args=params.arguments??{};
  if(!t||!validArgs(t,args)) return reply(error(id,-32602,'Invalid tool or arguments'));
  const k=key(session,id),generation=crypto.randomUUID();
  // Design decisions: active-call TTL and polling interval, not measured client limits.
  const ttlMs=120000,pollMs=100;
  try {
    await env.DB.prepare('DELETE FROM mcp_requests WHERE expires_at < ?').bind(Date.now()).run();
    await env.DB.prepare('INSERT INTO mcp_requests (request_key, generation, cancelled, expires_at, session_id) VALUES (?, ?, 0, ?, ?)')
      .bind(k,generation,Date.now()+ttlMs,session).run();
  } catch { return reply(error(id,-32000,'Request registration unavailable or duplicate active ID')); }
  const controller=new AbortController();
  const release=()=>controller.abort();
  request.signal.addEventListener('abort',release,{once:true});
  const execute=async()=> {
    let timer:ReturnType<typeof setTimeout>|undefined,finished=false;
    const cancelled=new Promise<never>((_,reject)=> {
      controller.signal.addEventListener('abort',()=>reject(new Error('cancelled')),{once:true});
      if(request.signal.aborted) controller.abort();
      const check=async()=> {
        try {
          const row=await env.DB.prepare('SELECT r.cancelled FROM mcp_requests r JOIN mcp_sessions s ON s.session_id = r.session_id WHERE r.request_key = ? AND r.generation = ? AND s.expires_at > ?')
            .bind(k,generation,Date.now()).first<{cancelled:number}>();
          if(!row || row.cancelled || Date.now()>=deadline) controller.abort();
        } catch { controller.abort(); }
        if(!finished&&!controller.signal.aborted) timer=setTimeout(check,pollMs);
      };
      timer=setTimeout(check,pollMs);
    });
    const deadline=Date.now()+ttlMs;
    try {
      const response=await Promise.race([invoke(request,env,dispatch,t,args,controller.signal),cancelled]);
      const text=await Promise.race([response.text(),cancelled]);
      return result(id,{content:[{type:'text',text}],isError:!response.ok});
    } catch {
      return error(id,-32000,controller.signal.aborted?'Request cancelled or transport deadline reached':'Tool execution failed');
    } finally {
      finished=true;if(timer) clearTimeout(timer);
      request.signal.removeEventListener('abort',release);
      await env.DB.prepare('DELETE FROM mcp_requests WHERE request_key = ? AND generation = ?').bind(k,generation).run();
    }
  };
  const progressToken=params._meta?.progressToken;
  if(typeof progressToken==='string'||typeof progressToken==='number') {
    const encoder=new TextEncoder();
    const stream=new ReadableStream<Uint8Array>({start(stream) {
      const emit=(msg:unknown)=>stream.enqueue(encoder.encode(`event: message\ndata: ${JSON.stringify(msg)}\n\n`));
      emit({jsonrpc:'2.0',method:'notifications/progress',params:{progressToken,progress:0,total:1}});
      void execute().then(value=> {
        try { emit(value);stream.close(); } catch { /* Disconnect does not cancel durable application waits. */ }
      }).catch(()=> { try { stream.error(new Error('Transport failed')); } catch {} });
    },cancel() {
      // Release only this bounded observation. The durable wait_id survives disconnect.
      controller.abort();
    }});
    return new Response(stream,{headers:{'content-type':'text/event-stream','cache-control':'no-store'}});
  }
  return reply(await execute());
}
