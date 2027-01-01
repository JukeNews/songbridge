// Actual Chrome same-loopback switch of exact synthetic release packs. No provider calls.
import {spawn,spawnSync} from 'node:child_process';
import {readFileSync,mkdtempSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {createHash} from 'node:crypto';
import {createServer} from 'node:http';
import {setTimeout as delay} from 'node:timers/promises';
const need=(ok,msg)=>{if(!ok)throw Error(msg)};
const sha=b=>createHash('sha256').update(b).digest('hex');
const dir=resolve(process.argv[2]);
const receipt=JSON.parse(readFileSync(join(dir,'qualification.json'),'utf8'));
need(receipt.scope.startsWith('synthetic local release metadata'),'not synthetic release qualification');
const entries=[receipt.legacy,receipt.bootstrap,receipt.staged];
const checkBytes=()=>entries.every(entry=>Object.entries(entry.sha256).every(([name,hash])=>sha(readFileSync(join(dir,entry.folder,name)))===hash));
need(checkBytes(),'exact package file mismatch before browser');
const chrome=['google-chrome','chromium','chromium-browser'].map(n=>spawnSync('which',[n],{encoding:'utf8'})).find(r=>r.status===0)?.stdout.trim();
need(chrome,'real Chrome unavailable');
const profile=mkdtempSync(join(dir,'chrome-offline-profile-'));
const allowed=new Set(), served=[], external=[], appNetwork=[], errors=[];
async function serve(entry,port=0){
 const body=readFileSync(join(dir,entry.folder,'index.html'));
 need(sha(body)===entry.sha256['index.html'],'serve exact reviewed source bytes');
 const server=createServer((req,res)=>{
  if(req.method==='GET'&&req.url==='/'&&req.headers.host==='127.0.0.1:'+server.address().port){
   served.push({folder:entry.folder,sha256:sha(body)});res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'});res.end(body);
  }else{res.writeHead(404,{'Cache-Control':'no-store'});res.end()}
 });
 await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(port,'127.0.0.1',resolve)});
 const p=server.address().port,url='http://127.0.0.1:'+p+'/';
 allowed.add(url);allowed.add(url+'favicon.ico');
 return {server,port:p,url,entry};
}
async function stop(s){if(!s)return;allowed.delete(s.url);allowed.delete(s.url+'favicon.ico');await new Promise((resolve,reject)=>{s.server.close(err=>err?reject(err):resolve());s.server.closeAllConnections()})}
function connection(child,onEvent){
 let id=0,buf=Buffer.alloc(0),closed=false,stderr='';const pending=new Map();
 function rejectAll(err){closed=true;for(const p of pending.values()){clearTimeout(p.timer);p.reject(err)}pending.clear()}
 child.on('error',rejectAll);child.on('exit',(code,signal)=>rejectAll(Error('Chrome exited '+code+'/'+signal+': '+stderr.slice(-1500))));
 child.stderr.on('data',d=>{stderr=(stderr+d.toString()).slice(-4000)});
 child.stdio[3].on('error',rejectAll);child.stdio[4].on('error',rejectAll);
 child.stdio[4].on('data',chunk=>{try{buf=Buffer.concat([buf,chunk]);for(let p;(p=buf.indexOf(0))!==-1;){const line=buf.subarray(0,p);buf=buf.subarray(p+1);if(!line.length)continue;const m=JSON.parse(line.toString('utf8'));if(!m.id){onEvent(m);continue}if(!pending.has(m.id))continue;const x=pending.get(m.id);pending.delete(m.id);clearTimeout(x.timer);m.error?x.reject(Error(x.method+': '+JSON.stringify(m.error))):x.resolve(m.result??{})}}catch(e){rejectAll(e)}});
 return (method,params={},sessionId)=>new Promise((resolve,reject)=>{if(closed)return reject(Error('Chrome connection closed'));const n=++id,timer=setTimeout(()=>{pending.delete(n);reject(Error('CDP deadline '+method))},15000);pending.set(n,{resolve,reject,timer,method});child.stdio[3].write(JSON.stringify({id:n,method,params,...(sessionId?{sessionId}:{})})+'\0')});
}
const child=spawn(chrome,['--headless=new','--disable-gpu','--disable-extensions','--disable-background-networking','--no-first-run','--no-default-browser-check','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--no-proxy-server','--user-data-dir='+profile,'--remote-debugging-pipe','about:blank'],{stdio:['ignore','ignore','pipe','pipe','pipe']});
const send=connection(child,m=>{
 if(m.method==='Fetch.requestPaused'){
  const url=m.params.request.url;
  const local=allowed.has(url);
  if(!local)external.push(url);
  send(local?'Fetch.continueRequest':'Fetch.failRequest',local?{requestId:m.params.requestId}:{requestId:m.params.requestId,errorReason:'BlockedByClient'},m.sessionId).catch(e=>errors.push(String(e)));
 }
});
let site=null,tab=null;const results=[];
async function open(s){
 const {targetId}=await send('Target.createTarget',{url:'about:blank'});
 const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
 const call=(m,p={})=>send(m,p,sessionId);
 await call('Page.enable');await call('Runtime.enable');await call('Network.enable');await call('Network.setCacheDisabled',{cacheDisabled:true});
 await call('Fetch.enable',{patterns:[{urlPattern:'*',requestStage:'Request'}]});
 await call('Page.addScriptToEvaluateOnNewDocument',{source:"window.__sbAppNetwork=[];window.fetch=(...args)=>{window.__sbAppNetwork.push('fetch');return Promise.reject(Error('offline synthetic fixture'))};XMLHttpRequest.prototype.send=function(){window.__sbAppNetwork.push('xhr');throw Error('offline synthetic fixture')};"});
 const n=await call('Page.navigate',{url:s.url});
 need(!n.errorText,n.errorText);
 const ev=async expression=>{const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});need(!r.exceptionDetails,JSON.stringify(r.exceptionDetails));return r.result.value};
 let ready=false;
 for(let i=0;i<60;i++){
  try{ready=await ev('location.href==='+JSON.stringify(s.url)+'&&document.readyState==="complete"&&!!document.getElementById("cfg-spotify-id")&&Array.isArray(window.__sbAppNetwork)')}catch{}
  if(ready)break;await delay(150)
 }
 need(ready,'loopback page load timeout');
 need(served.some(r=>r.folder===s.entry.folder&&r.sha256===s.entry.sha256['index.html']),'wrong served bytes');
 return{targetId,ev,url:s.url};
}
const sample="(()=>({url:location.href, origin:location.origin, spotify:document.getElementById('cfg-spotify-id').value,youtube:document.getElementById('cfg-yt-id').value,localKeys:Object.keys(localStorage).sort(),sessionKeys:Object.keys(sessionStorage).sort(),storage:[localStorage.getItem('spotify_client_id'),localStorage.getItem('youtube_client_id')],network:window.__sbAppNetwork,updates:document.getElementById('check-updates').checked,controls:['btn-transfer-sp','btn-transfer-yt','btn-export-amz','btn-all','m-btn-yt','m-btn-amz'].map(id=>document.getElementById(id).disabled),theme:document.documentElement.dataset.sbTheme??null,motif:document.documentElement.dataset.sbMotif??null}))()";
const sp='QA-ONLY-NOT-REAL-SPOTIFY-ID',yt='QA-ONLY-NOT-REAL-YOUTUBE-ID';
function disconnected(q){
 need(q.sessionKeys.length===0&&q.network.length===0&&q.controls.every(Boolean)&&!q.updates,'provider/token/update fence '+JSON.stringify(q));appNetwork.push(...q.network)
}
function retained(q,expectedURL,configured){
 disconnected(q);need(q.url===expectedURL&&q.origin===new URL(expectedURL).origin,'origin/path drift');
 need(q.spotify===(configured?sp:'')&&q.youtube===(configured?yt:'')&&JSON.stringify(q.storage)===JSON.stringify(configured?[sp,yt]:[null,null]),'configuration mismatch');
 const keys=configured?['spotify_client_id','youtube_client_id']:[];need(keys.every(k=>q.localKeys.includes(k))&&q.localKeys.every(k=>keys.includes(k)||['songbridge:appearance:theme:v1','songbridge:appearance:motif:v1'].includes(k)),'unexpected storage key');
}
async function closeTab(){if(tab){const r=await send('Target.closeTarget',{targetId:tab.targetId});need(r.success,'tab close failed');tab=null}}
try{
 site=await serve(entries[0]);const originalPort=site.port,originalURL=site.url;
 tab=await open(site);retained(await tab.ev(sample),originalURL,false);
 await tab.ev('(()=>{for(const [id,v] of '+JSON.stringify([['cfg-spotify-id',sp],['cfg-yt-id',yt]])+'){const e=document.getElementById(id);e.value=v;e.dispatchEvent(new Event("input",{bubbles:true}))}return true})()');
 let q=await tab.ev(sample);retained(q,originalURL,true);results.push({step:'legacy configuration saved through actual input handlers',...q});
 await closeTab();await stop(site);site=null;
 site=await serve(entries[1],originalPort);need(site.url===originalURL,'bootstrap URL changed');
 tab=await open(site);q=await tab.ev(sample);retained(q,originalURL,true);
 need(q.theme==='obsidian'&&q.motif==='dots','bootstrap default visual settings');
 await tab.ev('(()=>{for(const [id,v] of [["sb-theme","solar"],["sb-motif","ascii"]]){const e=document.getElementById(id);e.value=v;e.dispatchEvent(new Event("change"))}return true})()');
 q=await tab.ev(sample);retained(q,originalURL,true);need(q.theme==='solar'&&q.motif==='ascii','bootstrap preference input failed');results.push({step:'manual bootstrap same origin preserves configuration',...q});
 await closeTab();await stop(site);site=null;
 site=await serve(entries[2],originalPort);need(site.url===originalURL,'future stage URL changed');
 tab=await open(site);q=await tab.ev(sample);retained(q,originalURL,true);need(q.theme==='solar'&&q.motif==='ascii','staged visual preferences lost');results.push({step:'manual switch staged package retains configuration and appearance',...q});
 await closeTab();const negative=await serve(entries[2]);try{need(negative.port!==originalPort,'negative port reused live original');tab=await open(negative);q=await tab.ev(sample);retained(q,negative.url,false);need(q.theme==='obsidian'&&q.motif==='dots','unrelated origin retained appearance preferences');results.push({step:'different-port negative: no configuration or appearance transferred',...q});await closeTab()}finally{await stop(negative)}
 const decorative=url=>/^https:\/\/(fonts\.googleapis\.com|fonts\.gstatic\.com|cdnjs\.cloudflare\.com)\//.test(url);
 need(external.every(decorative)&&appNetwork.length===0&&errors.length===0&&checkBytes(),'unexpected blocked URL/error or file mutation '+JSON.stringify({external,appNetwork,errors}));
 const folderOrder=served.map(r=>r.folder);
 need(entries.every(e=>folderOrder.includes(e.folder))&&results.length===4,'actual package loads missing');
 console.log(JSON.stringify({scope:'actual headless Chrome; synthetic IDs, exact local release bytes, separate closed tabs/servers, no live accounts or provider calls',results,served,blockedDecorativeRequests:external.length,appNetwork:appNetwork.length,originalsUnchanged:true}));
 await stop(site);site=null;await send('Browser.close').catch(()=>{});
}finally{
 if(tab)await closeTab().catch(()=>{});
 if(site)await stop(site).catch(()=>{});
 if(child.exitCode===null&&child.signalCode===null){child.kill();await Promise.race([new Promise(r=>child.once('exit',r)),delay(3000)]);if(child.exitCode===null&&child.signalCode===null){child.kill('SIGKILL');await Promise.race([new Promise(r=>child.once('exit',r)),delay(1000)])}}
 // Disposable hosted runner only; no browser profile artifact is uploaded.
}
