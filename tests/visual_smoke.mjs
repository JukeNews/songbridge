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
need(mod&&sha(mod)==='328e7c5746578ae9c00c2c5eb7137d0b4b3ca7cf279b30ebb0c4ebb4cb0ed467','operation module changed');

const LIBRARY_SUFFIX=String.raw`
// Fixture-only, appended to generated temp file after exact real module. Never ship.
(() => {
 const must=(v,m)=>{if(!v)throw Error(m)};
 const transferIds=['btn-transfer-sp','btn-transfer-yt','btn-export-amz','btn-all','m-btn-yt','m-btn-amz'];
 const prefKeys=new Set(['songbridge:appearance:theme:v1','songbridge:appearance:motif:v1']);
 const accountState=()=>JSON.stringify({tokens:[state.spotifyToken,state.spotifyTargetToken,state.youtubeToken],ids:[CONFIG.SPOTIFY_CLIENT_ID,CONFIG.YOUTUBE_CLIENT_ID],sessionKeys:Object.keys(sessionStorage).sort(),localKeys:Object.keys(localStorage).filter(k=>!prefKeys.has(k)).sort(),failed:state.failedSongs.length,success:state.successCount,transferring:state.isTransferring,last:state.lastTransfer,pills:['pill-spotify','pill-yt'].map(id=>document.getElementById(id).className),disabled:transferIds.map(id=>document.getElementById(id).disabled)});
 must(state.spotifyToken===null&&state.spotifyTargetToken===null&&state.youtubeToken===null&&!CONFIG.SPOTIFY_CLIENT_ID&&!CONFIG.YOUTUBE_CLIENT_ID,'fresh non-account session required');
 must(Object.keys(sessionStorage).length===0&&Object.keys(localStorage).filter(k=>!prefKeys.has(k)).length===0&&transferIds.every(id=>document.getElementById(id).disabled),'unexpected account storage/control state');
 const baseline=accountState();
 const triples=[['Orbit Lantern — a deliberately long synthetic title with accents Áé ñ 車','QA Indigo Ensemble','Invented Test Album'],['Pocket Orbit','QA Copper Duo','Invented Test Album'],['Azul & cobre <demo>','QA Unicode Ensemble','Imaginary Disc']];
 for(let i=3;i<30;i++)triples.push(['Synthetic Track '+String(i+1).padStart(2,'0'),'QA Artist '+(i%5+1),'Imaginary Disc']);
 state.songs=triples.map(([title,artist,album],i)=>({id:'qa-'+i,title,artist,album,duration_ms:i===2?3678000:61000+i*7000,imageUrl:'',spotifyUrl:'',checked:true,ytStatus:null}));
 state.filteredSongs=[...state.songs];
 document.getElementById('spotify-connect-state').style.display='none';
 document.getElementById('spotify-connected-state').style.display='flex';
 document.getElementById('song-controls').style.display='flex';
 document.getElementById('spotify-user-name').textContent='Synthetic QA library';
 document.getElementById('spotify-avatar').textContent='QA';
 document.querySelector('#spotify-user-bar .user-service').textContent='No account connected';
 renderSongList();updateCountBadge();
 Object.defineProperty(window,'__sbVisualQA',{value:Object.freeze({
 snapshot(){return {n:state.songs.length,filtered:state.filteredSongs.map(s=>s.id),checked:state.songs.filter(s=>s.checked).map(s=>s.id),rows:[...document.querySelectorAll('.song-row')].map(r=>({title:r.querySelector('.song-title').textContent,checked:r.querySelector('.song-cb').checked})),badge:document.getElementById('count-badge').textContent,all:(()=>{const e=document.getElementById('cb-all');return e?{checked:e.checked,indeterminate:e.indeterminate}:null})(),active:document.activeElement?.id||'',search:document.getElementById('search-input').value,providerUnchanged:accountState()===baseline,fetchAttempts:window.__sbVisualFetchAttempts??-1}},
 showTestResult(){state.failedSongs=[state.songs[0]];state.successCount=29;showSuccess()},
 verifyTestResult(){return {success:state.successCount,failed:state.failedSongs.length,fetchAttempts:window.__sbVisualFetchAttempts,confetti:window.__sbVisualConfetti,active:document.activeElement?.id,visible:document.getElementById('success-overlay').classList.contains('visible'),inert:[...document.querySelectorAll('header,main,#setup-card,#config-inputs,.sb-signal,.mobile-bottom')].map(x=>x.inert)}},
 clearTestResult(){state.failedSongs=[];state.successCount=0}
 })});
})();
`;
function buildFixture(populated){
 if(!populated)return html;
 const tag='<script type="module">',start=html.indexOf(tag)+tag.length,end=html.indexOf('</script>',start);
 need(html.split(tag).length===2&&end>start&&html.slice(start,end)===mod,'fixture operational module anchor mismatch');
 return html.slice(0,end)+'\n'+LIBRARY_SUFFIX+'\n'+html.slice(end);
}
async function exerciseLibrary(call,evaluate){
 const snapshot=()=>evaluate('window.__sbVisualQA.snapshot()');
 const checked=async()=>{const x=await snapshot();need(x.providerUnchanged&&x.fetchAttempts===0,'provider/network state changed');return x};
 async function pointer(selector,index=0,offset=.5){const p=await evaluate(`(()=>{const e=document.querySelectorAll(${JSON.stringify(selector)})[${index}];if(!e)throw Error('missing target');e.scrollIntoView({block:'center',inline:'nearest'});const r=e.getBoundingClientRect(),x=r.left+r.width*${offset},y=r.top+r.height/2,hit=document.elementFromPoint(x,y);return {x,y,visible:r.width>0&&r.height>0&&x>=0&&x<innerWidth&&y>=0&&y<innerHeight,hit:hit===e||e.contains(hit)}})()`);need(p.visible&&p.hit,`pointer target clipped/covered ${selector}: ${JSON.stringify(p)}`);await call('Input.dispatchMouseEvent',{type:'mouseMoved',x:p.x,y:p.y});await call('Input.dispatchMouseEvent',{type:'mousePressed',x:p.x,y:p.y,button:'left',buttons:1,clickCount:1});await call('Input.dispatchMouseEvent',{type:'mouseReleased',x:p.x,y:p.y,button:'left',buttons:0,clickCount:1})}
 async function key(key,code,n,modifiers=0){await call('Input.dispatchKeyEvent',{type:'keyDown',key,code,windowsVirtualKeyCode:n,nativeVirtualKeyCode:n,modifiers});await call('Input.dispatchKeyEvent',{type:'keyUp',key,code,windowsVirtualKeyCode:n,nativeVirtualKeyCode:n,modifiers})}
 async function search(value){await pointer('#search-input');await key('a','KeyA',65,2);await key('Backspace','Backspace',8);if(value)await call('Input.insertText',{text:value});const s=await checked();need(s.search===value&&s.active==='search-input','keyboard input/search focus not retained');return s}
 const badge=(s,n,m)=>need(s.badge===`${n} selected · ${m} shown`,`incorrect badge: ${s.badge}`);
 const all=(s,yes,mixed)=>need(s.all&&s.all.checked===yes&&s.all.indeterminate===mixed,'select-all state mismatch');
 let s=await checked();need(s.n===30&&s.filtered.length===30&&s.checked.length===30&&s.rows.length===30&&s.rows.every(r=>r.checked)&&s.rows[2].title==='Azul & cobre <demo>','initial exact fixture');badge(s,30,30);all(s,true,false);
 s=await search('  OrBiT  ');need(JSON.stringify(s.filtered)==='["qa-0","qa-1"]'&&s.rows.length===2,'case/trim filter');badge(s,30,2);all(s,true,false);
 await pointer('#cb-all');s=await checked();need(s.checked.length===28&&!s.checked.includes('qa-0')&&!s.checked.includes('qa-1')&&s.rows.every(r=>!r.checked)&&s.active==='cb-all','filtered deselect/focus restore');badge(s,28,2);all(s,false,false);
 await pointer('.song-cb');s=await checked();need(s.checked.length===29&&s.checked.includes('qa-0')&&!s.checked.includes('qa-1')&&s.rows[0].checked&&!s.rows[1].checked,'pointer checkbox exactly one toggle');badge(s,29,2);all(s,false,true);
 await key(' ','Space',32);s=await checked();need(s.checked.length===28&&!s.rows[0].checked,'keyboard Space checkbox exactly one toggle');all(s,false,false);
 await pointer('.song-check-target',0,.12);s=await checked();need(s.checked.length===29&&s.rows[0].checked,'actual padding-label reselect exactly once');all(s,false,true);
 await pointer('.song-row .song-title',1);s=await checked();need(s.checked.length===30&&s.rows.every(r=>r.checked),'actual row pointer toggle');badge(s,30,2);all(s,true,false);
 s=await search('no synthetic matching phrase');need(s.filtered.length===0&&s.rows.length===0&&s.checked.length===30&&s.all===null,'no results preserves global selection');badge(s,30,0);
 s=await search('');need(s.filtered.length===30&&s.rows.length===30&&s.checked.length===30,'clear filter restores rows');badge(s,30,30);all(s,true,false);
 await pointer('#cb-all');s=await checked();need(s.checked.length===0&&s.rows.every(r=>!r.checked)&&s.active==='cb-all','all deselect focus restore');badge(s,0,30);all(s,false,false);
 await key(' ','Space',32);s=await checked();need(s.checked.length===30&&s.rows.every(r=>r.checked)&&s.active==='cb-all','keyboard all select focus restore');badge(s,30,30);all(s,true,false);
 await pointer('#search-input');
 await evaluate('window.__sbVisualQA.showTestResult(); true');
 let dialog=await evaluate('window.__sbVisualQA.verifyTestResult()');need(dialog.visible&&dialog.active==='success-title'&&dialog.inert.every(Boolean)&&dialog.confetti===0&&dialog.fetchAttempts===0,'real modal opening/reduced motion');
 await key('Tab','Tab',9);dialog=await evaluate('window.__sbVisualQA.verifyTestResult()');need(dialog.active==='btn-dl-failed','modal Tab to failed download');
 await key('Tab','Tab',9,8);dialog=await evaluate('window.__sbVisualQA.verifyTestResult()');need(dialog.active==='success-done','modal reverse wrap to Done');
 await key('Escape','Escape',27);dialog=await evaluate('window.__sbVisualQA.verifyTestResult()');need(!dialog.visible&&dialog.active==='search-input'&&dialog.inert.every(x=>!x)&&dialog.success===29&&dialog.failed===1&&dialog.confetti===0,'modal Escape result/focus restore');
 await evaluate('window.__sbVisualQA.clearTestResult(); true');s=await checked();
 return {passed:true,syntheticTracks:s.n,actualPointerKeyboardCases:11,modalKeyboardCases:4,providerUnchanged:s.providerUnchanged,fetchAttempts:s.fetchAttempts};
}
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
const dims=[['obsidian-desktop',1440,900,'obsidian','dots'],['biolum-tablet',768,900,'biolum','ascii'],['solar-mobile',390,844,'solar','dots'],['emerald-narrow',320,800,'emerald','ascii'],['ultraviolet-desktop',1280,800,'ultraviolet','ascii'],['library-obsidian-desktop',1440,900,'obsidian','dots',true],['library-biolum-tablet',768,900,'biolum','ascii',true],['library-solar-mobile',390,844,'solar','dots',true],['library-emerald-narrow',320,800,'emerald','ascii',true]];
const reports=[];
for(const [name,w,h,theme,motif,populated=false] of dims){const temp=mkdtempSync(join(dirname(out),'songbridge-cdp-'));let child;
 try{
  const url=pathToFileURL(join(temp,'index.html')).href;writeFileSync(join(temp,'index.html'),buildFixture(populated));
  child=spawn(chrome,['--headless=new','--disable-gpu','--disable-extensions','--disable-background-networking','--no-first-run','--no-default-browser-check','--host-resolver-rules=MAP * ~NOTFOUND',`--user-data-dir=${join(temp,'profile')}`,'--remote-debugging-pipe','about:blank'],{stdio:['ignore','ignore','pipe','pipe','pipe']});
  const send=connection(child);const {targetId}=await send('Target.createTarget',{url:'about:blank'});const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});const call=(m,p={})=>send(m,p,sessionId);
  await call('Page.enable');await call('Network.enable');await call('Network.setBlockedURLs',{urls:['http://*','https://*']});
  await call('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:false,screenWidth:w,screenHeight:h});await call('Page.bringToFront');
  if(populated){await call('Page.addScriptToEvaluateOnNewDocument',{source:"window.__sbVisualFetchAttempts=0;window.fetch=(...args)=>{window.__sbVisualFetchAttempts++;return Promise.reject(Error('Synthetic fixture: live network forbidden'))};window.__sbVisualConfetti=0;window.confetti=()=>{window.__sbVisualConfetti++}"});await call('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});}
  const nav=await call('Page.navigate',{url});need(!nav.errorText,nav.errorText);
  async function evaluate(expression){const x=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});need(!x.exceptionDetails,JSON.stringify(x.exceptionDetails));return x.result.value}
  let ready=false;for(let attempt=0;attempt<40;attempt++){try{ready=await evaluate(`location.href===${JSON.stringify(url)} && document.readyState==='complete' && !!document.getElementById('sb-theme') && (!${populated} || !!window.__sbVisualQA)`)}catch{}if(ready)break;await delay(200)}need(ready,'local fixture load deadline');
  await evaluate(`(()=>{const t=document.getElementById('sb-theme'),m=document.getElementById('sb-motif');t.value=${JSON.stringify(theme)};t.dispatchEvent(new Event('change'));m.value=${JSON.stringify(motif)};m.dispatchEvent(new Event('change'));return true})()`);
  let library=null,persisted=false;
  if(populated){
   library=await exerciseLibrary(call,evaluate);const epoch=await evaluate('performance.timeOrigin');await call('Page.reload');let loaded=false;
   for(let i=0;i<40;i++){try{loaded=await evaluate('performance.timeOrigin!=='+epoch+' && document.readyState==="complete" && !!window.__sbVisualQA')}catch{}if(loaded)break;await delay(200)}
   need(loaded,'reload deadline');const q=await evaluate('({theme:document.documentElement.dataset.sbTheme,motif:document.documentElement.dataset.sbMotif,qa:window.__sbVisualQA.snapshot()})');
   need(q.theme===theme&&q.motif===motif&&q.qa.n===30&&q.qa.checked.length===30&&q.qa.providerUnchanged&&q.qa.fetchAttempts===0,'actual theme reload/reset fixture');persisted=true;
   const list=await evaluate("(()=>{const e=document.getElementById('song-list-wrap');return {scroll:e.scrollHeight,client:e.clientHeight,wide:e.scrollWidth,inner:e.clientWidth}})()");need(list.scroll>list.client&&list.wide<=list.inner+1,'populated scroll list overflow or missing scroll');
   await evaluate("document.getElementById('panel-spotify').scrollIntoView({block:'start'}); true");
  }
  const measure=()=>evaluate(`(()=>{const t=document.getElementById('sb-theme'),m=document.getElementById('sb-motif');const r=document.documentElement,c=r.clientWidth;const visible=e=>e.getClientRects().length>0;const bad=[...document.querySelectorAll('button,select,input')].filter(visible).map(e=>({id:e.id||e.tagName,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right})).filter(z=>z.left < -1 || z.right>c+1);return {theme:r.dataset.sbTheme,motif:r.dataset.sbMotif,innerWidth,innerHeight,dpr:devicePixelRatio,clientWidth:c,rootScroll:r.scrollWidth,bodyScroll:document.body.scrollWidth,themeVisible:visible(t),motifVisible:visible(m),bad}})()`);
  const data=await measure();
  need(data.innerWidth===w&&data.innerHeight===h&&data.dpr===1,`viewport mismatch ${name}: ${JSON.stringify(data)}`);
  need(data.theme===theme&&data.motif===motif&&data.themeVisible&&data.motifVisible,`appearance mismatch ${name}`);
  need(data.rootScroll<=data.clientWidth+1&&data.bodyScroll<=data.clientWidth+1&&data.bad.length===0,`overflow ${name}: ${JSON.stringify(data)}`);
  const s=await call('Page.captureScreenshot',{format:'png',fromSurface:true,captureBeyondViewport:false});const png=Buffer.from(s.data,'base64');need(png.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))&&png.length>10000,'invalid PNG');const sw=png.readUInt32BE(16),sh=png.readUInt32BE(20);need(sw===w&&sh===h,`actual screenshot dimensions ${sw}x${sh}`);writeFileSync(join(out,name+'.png'),png,{flag:'wx'});const row={name,width:sw,height:sh,sha256:sha(png),dom:data,library,persisted};reports.push(row);console.log(JSON.stringify({captured:row}));
  await send('Target.closeTarget',{targetId});await send('Browser.close').catch(()=>{});
 }finally{if(child&&child.exitCode===null&&child.signalCode===null){child.kill();await Promise.race([new Promise(r=>child.once('exit',r)),delay(5000)]);if(child.exitCode===null&&child.signalCode===null){child.kill('SIGKILL');await Promise.race([new Promise(r=>child.once('exit',r)),delay(3000)])}}/* The disposable runner owns cleanup. Browser subprocesses may still close profile databases after Chrome exits. Do not upload these synthetic profiles. */}
}
console.log(JSON.stringify({scope:'real local headless Chrome CSS viewport and same-page capture; synthetic disconnected + fabricated library, no account or transfer',screenshots:reports}));
