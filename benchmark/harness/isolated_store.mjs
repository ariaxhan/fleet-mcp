// Local personal-project Worker isolation. No shared or remote stores are modified.
import {execFileSync,spawn} from 'node:child_process';
import {createHmac,randomBytes} from 'node:crypto';
import {mkdirSync,readFileSync,writeFileSync,rmSync,existsSync,readdirSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {fileURLToPath} from 'node:url';
const repo=resolve(fileURLToPath(new URL('../..',import.meta.url)));
const cli=argv=>execFileSync(join(repo,'node_modules/.bin/wrangler'),argv,{cwd:repo,encoding:'utf8',stdio:['ignore','pipe','pipe']});
export const sql=(state,command)=>JSON.parse(cli(['d1','execute','fleet-mcp-staging','--env','staging','--local','--persist-to',state,'--command',command,'--json']));
export function reset(run,root=join(repo,'benchmark/work/stores'),port=8788){
 if(!/^[A-Za-z0-9_-]{1,80}$/.test(run))throw Error('invalid isolated run ID');
 const parent=resolve(root), dir=join(parent,run),state=join(dir,'state');
 // Restrict deletion to an explicit per-run child, never a shared Wrangler path.
 mkdirSync(parent,{recursive:true});rmSync(dir,{recursive:true,force:true});mkdirSync(dir,{recursive:true});
 cli(['d1','migrations','apply','fleet-mcp-staging','--env','staging','--local','--persist-to',state]);
 const key=randomBytes(32).toString('hex'),id=randomBytes(16).toString('hex');
 const token=`fmt_${id}.${randomBytes(32).toString('base64url')}`;
 const verifier=createHmac('sha256',key).update(token).digest('hex');
 const source=readFileSync(join(repo,'src/mcp.ts'),'utf8');
 const caps=[...new Set([...source.matchAll(/tool\('[^']+','[^']+','([^']+)'/g)].map(x=>x[1]))];
 const tools=[...source.matchAll(/tool\('([^']+)'/g)].map(x=>x[1]);
 sql(state,`INSERT INTO tokens VALUES ('${id}','${verifier}',1,'benchmark-local','personal','personal-docs','${JSON.stringify(caps)}','["ariaxhan/fleet-mcp"]','benchmark-isolation','${new Date().toISOString()}','2099-01-01',NULL)`);
 const tables=sql(state,"SELECT name FROM sqlite_master WHERE type='table'")[0].results.map(x=>x.name).filter(x=>!['tokens','namespaces','d1_migrations','sqlite_sequence','_cf_METADATA'].includes(x));
 const counts=Object.fromEntries(sql(state,tables.map(table=>`SELECT '${table}' AS name, COUNT(*) AS n FROM "${table}"`).join(';')).flatMap(r=>r.results).map(r=>[r.name,r.n]));
 // Tables seeded by schema migrations are policy/catalog rows, not cache state.
 const cacheTables=['computed_results','verification_runs','render_jobs','resources','versions','blobs','cache_leases'];
 const contentCounts=Object.fromEntries(cacheTables.filter(t=>t in counts).map(t=>[t,counts[t]]));
 if(Object.values(contentCounts).some(n=>n!==0))throw Error('fresh content stores not empty');
 const kv=JSON.parse(cli(['kv','key','list','--binding','CACHE','--env','staging','--local','--persist-to',state]));
 if(kv.length)throw Error('KV not empty');
 // R2 has no objects until writes occur. Inspect its actual storage directory after fresh allocation.
 const storageFiles=dir=>existsSync(dir)?readdirSync(dir,{recursive:true,withFileTypes:true}).filter(x=>x.isFile()).map(x=>x.name):[];
 const r2=join(state,'v3/r2'),r2files=storageFiles(r2),renderFiles=storageFiles(join(state,'v3/do/fleet-mcp-staging-RenderCoordinator'));
 const renderDir=join(state,'v3/do/fleet-mcp-staging-RenderCoordinator');
 const renderCount=Number(execFileSync('python3',['-c',`import sqlite3,pathlib,sys
n=0
for p in pathlib.Path(sys.argv[1]).glob('*.sqlite'):
 c=sqlite3.connect(p)
 for (table,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
  n+=c.execute('SELECT COUNT(*) FROM "'+table+'"').fetchone()[0]
print(n)`,renderDir],{encoding:'utf8'}).trim());
 if(renderCount)throw Error('fresh render DO storage unexpectedly populated');
 if(r2files.length)throw Error('fresh R2 storage unexpectedly populated');
 const connection={origin:`http://127.0.0.1:${port}`,mcp_url:`http://127.0.0.1:${port}/mcp`,token,key,state,port,tools};
 const connectionPath=join(dir,'connection.json');writeFileSync(connectionPath,JSON.stringify(connection),{mode:0o600});
 return {schema:'fleet-mcp/cold-reset/v1',run_id:run,namespace:`isolated-local-${run}`,isolation:'dedicated Wrangler D1/KV/R2/DO persist directory per run',connection_file:connectionPath,kv_entries:kv.length,verify_entries:counts.verification_runs??0,render_entries:renderCount,d1_content_counts:contentCounts,kv_list:kv,r2_storage_files:r2files,render_storage_files:renderFiles,mcp_url:connection.mcp_url,at:new Date().toISOString()};
}
export async function start(connection){
 const server=spawn(join(repo,'node_modules/.bin/wrangler'),['dev','--env','staging','--local','--port',String(connection.port),'--persist-to',connection.state,'--var',`TOKEN_HMAC_KEY:${connection.key}`],{cwd:repo,stdio:['ignore','pipe','pipe']});
 await new Promise((ok,bad)=>{let log='';const timer=setTimeout(()=>bad(Error('Worker startup deadline')),60000);const read=b=>{log+=b;if(log.includes('Ready on')){clearTimeout(timer);ok();}};server.stdout.on('data',read);server.stderr.on('data',read);server.once('exit',code=>{clearTimeout(timer);bad(Error('Worker exit '+code+' '+log));});});
 return server;
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const [action,run,root,port]=process.argv.slice(2);
 if(action==='reset')console.log(JSON.stringify(reset(run,root,port?Number(port):8788)));
 else if(action==='serve'){const c=JSON.parse(readFileSync(run,'utf8'));const server=await start(c);process.on('SIGTERM',()=>server.kill('SIGTERM'));process.on('SIGINT',()=>server.kill('SIGINT'));await new Promise(r=>server.once('exit',r));}
 else throw Error('usage: isolated_store.mjs reset RUN [ROOT] [PORT] | serve CONNECTION');
}
