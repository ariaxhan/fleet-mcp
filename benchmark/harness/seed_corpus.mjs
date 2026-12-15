// Import only immutable, committed personal-project reference files into the run's isolated Worker.
import {readFileSync,readdirSync} from 'node:fs';
import {resolve,join,relative} from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const [connectionFile,manifestFile]=process.argv.slice(2);
const root=resolve(fileURLToPath(new URL('../..',import.meta.url))),c=JSON.parse(readFileSync(connectionFile)),task=JSON.parse(readFileSync(manifestFile));
const corpus=resolve(root,task.treatment_corpus),h=createHash('sha256'),files=[];
function walk(dir){for(const entry of readdirSync(dir,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){const p=join(dir,entry.name);if(entry.isDirectory())walk(p);else{const bytes=readFileSync(p),name=relative(corpus,p);h.update(name+'\0');h.update(createHash('sha256').update(bytes).digest('hex')+'\0');files.push({p,bytes});}}}
walk(corpus);if(h.digest('hex')!==task.treatment_corpus_sha256)throw Error('treatment corpus hash mismatch');
const commit=execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim();
const receipts=[];
for(const {p,bytes} of files){const path=relative(root,p);const committed=execFileSync('git',['show',`${commit}:${path}`],{cwd:root});if(!committed.equals(bytes))throw Error('corpus bytes differ from committed source');
 const r=await fetch(c.origin+'/v1/docs/publish',{method:'POST',headers:{authorization:`Bearer ${c.token}`,'content-type':'application/json'},body:JSON.stringify({body:bytes.toString('utf8'),source:{repo:'ariaxhan/fleet-mcp',commit,path},source_observed_at:new Date().toISOString(),change_note:'Frozen personal benchmark input',idempotency_key:createHash('sha256').update(task.task_id+path).digest('hex')})});const body=await r.json();if(r.status!==201)throw Error(JSON.stringify(body));receipts.push({path,status:r.status,body});}
console.log(JSON.stringify({corpus_sha256:task.treatment_corpus_sha256,source_commit:commit,resources:receipts}));
