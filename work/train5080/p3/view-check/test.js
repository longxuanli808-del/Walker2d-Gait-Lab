'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const elements={},draws=[],requests=[];
const lookup=id=>elements[id]??={dataset:{},style:{},setAttribute(k,v){this[k]=v},insertAdjacentHTML(){},replaceChildren(...items){this.options=items},children:[],getContext(){return {id}},clientWidth:400,clientHeight:225};
const window={addEventListener(){},drawAB(c,w,h,f,m){ assert.equal(w,400);assert.equal(h,225);draws.push([c.id,m,f])}};
const context={window,document:{getElementById:lookup},Option:class{constructor(label,key){this.label=label;this.key=key}},requestAnimationFrame(){},ResizeObserver:class{observe(){}},AbortController,setTimeout(){},clearTimeout(){},fetch:async path=>{requests.push(path);return {ok:true,json:async()=>JSON.parse(fs.readFileSync(path))}}};
lookup('bundle').textContent=fs.readFileSync('bundle.json','utf-8');
const live=JSON.parse(lookup('bundle').textContent)===null;
const script=fs.readFileSync('code.js','utf8');
vm.createContext(context);
vm.runInContext(script,context);
const run=s=>vm.runInContext(s,context);
const wait=()=>new Promise(resolve=>setImmediate(resolve));
async function test(){
 await wait();
 const el=elements;
 const confirm=(id,t,m='both')=>{
  assert.equal(el.warning.textContent,'');
  assert.equal(el.seed.value,String(id));assert.equal(el.step.value,String(t));
  assert.equal(draws.at(-1)[1],m);
  assert.equal(draws.at(-2)[1],m);
  assert.equal(draws.at(-1)[0],'sceneb');
  assert.equal(draws.at(-2)[0],'scenea');
  assert.equal(draws.at(-1)[2].sample,draws.at(-2)[2].sample)
 };
 confirm(302,10000000);
 assert.equal(el.seed.options.length,2);assert.equal(el.step.options.length,58);
 el.seed.value='101';el.seed.onchange();await wait();
 confirm(101,10000000);
 for(const currentSeed of [302,101]){
 el.seed.value=String(currentSeed);el.seed.onchange();await wait();
 for(const entry of el.step.options){
   el.step.value=entry.key;
   el.step.onchange();await wait();
   confirm(currentSeed,entry.key);
   for(const frame of [0,1,93,199]){
     el.seek.value=frame;el.seek.oninput();
     assert.equal(draws.at(-1)[2].sample,frame*5);
     assert.equal(el.playText.textContent,'Play');
   }
   assert.equal(el.clock.textContent,'7.96 / 8.00 s');
 }
 }
 for(const m of ['raw','b2','both']){
   el.mode.onclick({target:{closest(){return {dataset:{v:m}}}}});
   confirm(101,10000000,m);
 }
 el.follow.onclick();await wait();confirm(302,10000000);
 assert.equal(!!requests.length,live);
 if(live){
   const m=JSON.parse(fs.readFileSync('manifest.json'));
   fs.copyFileSync('p3b101/clip-1004800.json','p3b302/clip-1004800.json');
   m.pairs[1].steps.push(1004800);
   fs.writeFileSync('manifest.json',JSON.stringify({...m,status:'done'}));
   await run('poll()');
   confirm(302,1004800);assert.equal(el.status.textContent,'Complete');
 }
 console.log(live?'Live':'Offline','verified',draws.length,'draws');
}
test().catch(e=>{console.error(e);process.exit(1)})
