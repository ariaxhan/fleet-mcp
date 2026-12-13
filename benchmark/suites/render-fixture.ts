// Synthetic Browser Rendering fixture copied from tests/render.test.ts (no real browser, no network).
import type { Browser } from '@cloudflare/puppeteer';
import { RenderHub } from '../../src/render';
import { setup } from '../../tests/harness';
import { authenticate } from '../../src/auth';

export async function fixture(fail=false,hang?:string) {
  const never=()=>new Promise<any>(()=>{});
  const timing=hang?{totalMs:60,cleanupMs:20}:undefined;
  const {env,db,tokens}=await setup();
  db.prepare("UPDATE tokens SET capabilities='[\"verify:render\"]' WHERE principal_id='publisher'").run();
  for(const who of ['agent','reader']) db.prepare(`UPDATE tokens SET capabilities='["verify:render"]' WHERE principal_id='${who}'`).run();
  const callers:Record<string,any>={};
  for(const who of ['publisher','agent','reader']) callers[who]=(await authenticate(new Request('https://fixture',{headers:{authorization:`Bearer ${tokens[who]}`}}),env,new Date()))!;
  const caller=callers.publisher;
  const data=new Map<string,any>();let alarm=0,launches=0,active=0,maxActive=0,closed=0;
  const storage:any={get:async(k:string)=>structuredClone(data.get(k)),put:async(k:string,v:any)=>{data.set(k,structuredClone(v));},
    list:async({prefix}:any)=>new Map([...data].filter(([k])=>k.startsWith(prefix)).map(([k,v])=>[k,structuredClone(v)])),
    setAlarm:async(n:number)=>{alarm=n;},transaction:async(fn:any)=>fn(storage)};
  const shot={bytes:[0]};let finish:()=>void=()=>{};
  const ready=new Promise<void>(r=>{finish=r;});
  if(hang==='r2') env.BLOBS.put=never;
  let browserCloses=0;
  const browser:any={connected:true,sessionId:()=> 'synthetic-session',version:async()=> 'synthetic-browser',close:async()=>{browserCloses++;browser.connected=false;if(hang==='browser-close') await never();},
    createBrowserContext:async()=>{
      if(hang==='context') return never();
      active++;maxActive=Math.max(active,maxActive);let cookies:any[]=[];
      return {id:crypto.randomUUID(),cookies:async()=>cookies,setCookie:async(c:any)=>{cookies.push(c);},
        close:async()=>{if(hang==='cleanup') await never();active--;closed++;},newPage:async()=>({setViewport:async()=>{},setContent:async()=>{},
          addStyleTag:async()=>{},waitForFunction:async()=>{await ready;if(fail) throw new Error('fixture timeout');},screenshot:async()=>['screenshot','browser-close'].includes(hang??'')?never():new Uint8Array([...shot.bytes,137,80,78,71])})};
    }};
  const hub=new RenderHub({storage} as DurableObjectState,env,async()=>{launches++;if(hang==='launch') return never();return browser as Browser;},timing);
  const callAs=async(who:string,path:string,input?:unknown)=>{
    const r=await hub.fetch(new Request('https://render'+path,{method:'POST',body:JSON.stringify({caller:callers[who],input})}));
    return {status:r.status,body:await r.json() as any};
  };
  const call=(path:string,input?:unknown)=>callAs('publisher',path,input);
  return {hub,call,callAs,shot,data,db,finish,browserCloses:()=>browserCloses,counts:()=>({launches,active,maxActive,closed,alarm})};
}

