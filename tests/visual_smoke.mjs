import {spawn,spawnSync} from 'node:child_process';
import {readFileSync,writeFileSync,mkdirSync,mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve,dirname} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {setTimeout as delay} from 'node:timers/promises';
const need=(ok,msg)=>{if(!ok)throw Error(msg)};
const sha=b=>createHash('sha256').update(b).digest('hex');
const root=join(dirname(fileURLToPath(import.meta.url)),'..');
const html=readFileSync(join(root,'index.html'),'utf8');
const mod=html.match(/<script type="module">([\s\S]*?)<\/script>/)?.[1];
need(mod&&sha(mod)==='e034e1c51aa02ec9dc173ad44e84a3915710d6a1e938fd57f3242cf224c37b9f','operation module changed');
const chrome=['google-chrome','chromium','chromium-browser'].map(n=>spawnSync('which',[n],{encoding:'utf8'})).find(r=>r.status===0)?.stdout.trim();
need(chrome,'real Chrome unavailable');
need(process.argv[2],'missing output directory');const out=resolve(process.argv[2]);mkdirSync(out);
function connection(child){let id=0,buf=Buffer.alloc(0),closed=false;const pending=new Map();let stderr='';
 function rejectAll(err){closed=true;for(const p of pending.values()){clearTimeout(p.timer);p.reject(err)}pending.clear()}
 child.on('error',rejectAll);child.on('exit',(code,signal)=>rejectAll(Error(`Chrome exited ${code}/${signal}: ${stderr.slice(-1500)}`)));
 child.stderr.on('data',d=>{stderr=(stderr+d.toString()).slice(-4000)});
 child.stdio[3].on('error',rejectAll);child.stdio[4].on('error',rejectAll);
 child.stdio[4].on('data',chunk=>{try{buf=Buffer.concat([buf,chunk]);for(let p;(p=buf.indexOf(0))!==-1;){const line=buf.subarray(0,p);buf=buf.subarray(p+1);if(!line.length)continue;const m=JSON.parse(line.toString('utf8'));if(!m.id||!pending.has(m.id))continue;const x=pending.get(m.id);pending.delete(m.id);clearTimeout(x.timer);m.error?x.reject(Error(`${x.method}: ${JSON.stringify(m.error)}`)):x.resolve(m.result??{})}}catch(e){rejectAll(e)}});
 return (method,params={},sessionId)=>new Promise((resolve,reject)=>{if(closed)return reject(Error('Chrome connection closed'));const n=++id;const timer=setTimeout(()=>{pending.delete(n);reject(Error(`CDP deadline ${method}`))},15000);pending.set(n,{resolve,reject,timer,method});child.stdio[3].write(JSON.stringify({id:n,method,params,...(sessionId?{sessionId}:{})})+'\0')});
}
const dims=[['obsidian-desktop',1440,900,'obsidian','dots'],['biolum-tablet',768,900,'biolum','ascii'],['solar-mobile',390,844,'solar','dots'],['emerald-narrow',320,800,'emerald','ascii'],['ultraviolet-desktop',1280,800,'ultraviolet','ascii']];
const reports=[];
for(const [name,w,h,theme,motif] of dims){const temp=mkdtempSync(join(dirname(out),'songbridge-cdp-'));let child;
 try{
  const url=pathToFileURL(join(temp,'index.html')).href;writeFileSync(join(temp,'index.html'),html);
  child=spawn(chrome,['--headless=new','--disable-gpu','--disable-extensions','--disable-background-networking','--no-first-run','--no-default-browser-check','--host-resolver-rules=MAP * ~NOTFOUND',`--user-data-dir=${join(temp,'profile')}`,'--remote-debugging-pipe','about:blank'],{stdio:['ignore','ignore','pipe','pipe','pipe']});
  const send=connection(child);const {targetId}=await send('Target.createTarget',{url:'about:blank'});const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});const call=(m,p={})=>send(m,p,sessionId);
  await call('Page.enable');await call('Network.enable');await call('Network.setBlockedURLs',{urls:['http://*','https://*']});
  await call('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:false,screenWidth:w,screenHeight:h});await call('Page.bringToFront');
  const nav=await call('Page.navigate',{url});need(!nav.errorText,nav.errorText);
  async function evaluate(expression){const x=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});need(!x.exceptionDetails,JSON.stringify(x.exceptionDetails));return x.result.value}
  let ready=false;for(let attempt=0;attempt<40;attempt++){try{ready=await evaluate(`location.href===${JSON.stringify(url)} && document.readyState==='complete' && !!document.getElementById('sb-theme')`)}catch{}if(ready)break;await delay(200)}need(ready,'local fixture load deadline');
  const data=await evaluate(`(()=>{const t=document.getElementById('sb-theme'),m=document.getElementById('sb-motif');t.value=${JSON.stringify(theme)};t.dispatchEvent(new Event('change'));m.value=${JSON.stringify(motif)};m.dispatchEvent(new Event('change'));const r=document.documentElement,c=r.clientWidth;const visible=e=>e.getClientRects().length>0;const bad=[...document.querySelectorAll('button,select,input')].filter(visible).map(e=>({id:e.id||e.tagName,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right})).filter(z=>z.left < -1 || z.right>c+1);return {theme:r.dataset.sbTheme,motif:r.dataset.sbMotif,innerWidth,innerHeight,dpr:devicePixelRatio,clientWidth:c,rootScroll:r.scrollWidth,bodyScroll:document.body.scrollWidth,themeVisible:visible(t),motifVisible:visible(m),bad}})()`);
  need(data.innerWidth===w&&data.innerHeight===h&&data.dpr===1,`viewport mismatch ${name}: ${JSON.stringify(data)}`);
  need(data.theme===theme&&data.motif===motif&&data.themeVisible&&data.motifVisible,`appearance mismatch ${name}`);
  need(data.rootScroll<=data.clientWidth+1&&data.bodyScroll<=data.clientWidth+1&&data.bad.length===0,`overflow ${name}: ${JSON.stringify(data)}`);
  const s=await call('Page.captureScreenshot',{format:'png',fromSurface:true,captureBeyondViewport:false});const png=Buffer.from(s.data,'base64');need(png.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))&&png.length>10000,'invalid PNG');const sw=png.readUInt32BE(16),sh=png.readUInt32BE(20);need(sw===w&&sh===h,`actual screenshot dimensions ${sw}x${sh}`);writeFileSync(join(out,name+'.png'),png,{flag:'wx'});const row={name,width:sw,height:sh,sha256:sha(png),dom:data};reports.push(row);console.log(JSON.stringify({captured:row}));
  await send('Target.closeTarget',{targetId});await send('Browser.close').catch(()=>{});
 }finally{if(child&&child.exitCode===null&&child.signalCode===null){child.kill();await Promise.race([new Promise(r=>child.once('exit',r)),delay(5000)]);if(child.exitCode===null&&child.signalCode===null){child.kill('SIGKILL');await Promise.race([new Promise(r=>child.once('exit',r)),delay(3000)])}}/* The disposable runner owns cleanup. Browser subprocesses may still close profile databases after Chrome exits. Do not upload these synthetic profiles. */}
}
console.log(JSON.stringify({scope:'real local headless Chrome CSS viewport and same-page capture; synthetic disconnected only',screenshots:reports}));
