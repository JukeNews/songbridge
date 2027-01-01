import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {dirname,join} from 'node:path';
const html=readFileSync(join(dirname(fileURLToPath(import.meta.url)),'..','index.html'),'utf8');
const code=html.match(/<script id="sb-appearance-script">([\s\S]*?)<\/script>/)?.[1];
assert.ok(code);const run=new Function('document','localStorage',code);
const tk='songbridge:appearance:theme:v1', mk='songbridge:appearance:motif:v1';
function fixture(saved={},blocked=false,missing=null){
 const root={dataset:{}}, controls={}, writes=[];
 for(const id of ['sb-theme','sb-motif'])if(id!==missing){controls[id]={value:'',events:{},addEventListener(n,cb){this.events[n]=cb}}}
 const store=Object.assign(Object.create(null),saved);
 run({documentElement:root,getElementById:id=>controls[id]},{
  getItem(k){if(blocked)throw Error('unavailable');return store[k]??null},
  setItem(k,v){if(blocked)throw Error('unavailable');writes.push([k,v]);store[k]=v}
 });
 return {root,controls,writes,store,change(id,v){controls[id].value=v;controls[id].events.change()}};
}
test('appearance defaults without writes',()=>{const f=fixture();assert.deepEqual(f.root.dataset,{sbTheme:'obsidian',sbMotif:'dots'});assert.deepEqual(f.writes,[])});
test('preferences restored',()=>{const f=fixture({[tk]:'solar',[mk]:'ascii'});assert.deepEqual(f.root.dataset,{sbTheme:'solar',sbMotif:'ascii'})});
test('invalid saved values are rejected',()=>{const f=fixture({[tk]:'<img>',[mk]:'constructor'});assert.deepEqual(f.root.dataset,{sbTheme:'obsidian',sbMotif:'dots'})});
test('theme update changes only theme preference',()=>{const f=fixture({[tk]:'solar',[mk]:'ascii',oauth_state:'synthetic'});f.change('sb-theme','emerald');assert.deepEqual(f.root.dataset,{sbTheme:'emerald',sbMotif:'ascii'});assert.deepEqual(f.writes,[[tk,'emerald']]);assert.equal(f.store.oauth_state,'synthetic')});
test('motif update changes only motif preference',()=>{const f=fixture({[tk]:'biolum'});f.change('sb-motif','ascii');assert.deepEqual(f.root.dataset,{sbTheme:'biolum',sbMotif:'ascii'});assert.deepEqual(f.writes,[[mk,'ascii']])});
test('invalid control value resets to safe canonical',()=>{const f=fixture();f.change('sb-theme','__proto__');assert.equal(f.controls['sb-theme'].value,'obsidian');assert.equal(f.root.dataset.sbTheme,'obsidian')});
test('blocked local storage still allows visual selection',()=>{const f=fixture({},true);f.change('sb-theme','ultraviolet');assert.equal(f.root.dataset.sbTheme,'ultraviolet');assert.deepEqual(f.writes,[])});
test('missing theme control does not break motif',()=>{const f=fixture({[mk]:'ascii'},false,'sb-theme');assert.equal(f.root.dataset.sbMotif,'ascii');assert.equal(f.root.dataset.sbTheme,undefined)});
