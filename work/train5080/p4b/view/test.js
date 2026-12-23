/* Development fixture. No server endpoints or remote activity. */
'use strict';
const vm=require('node:vm'),assert=require('node:assert/strict'),fs=require('node:fs');
const elements={},draws=[],requests=[];
const lookup=id=>elements[id]??={dataset:{},style:{},setAttribute(k,v){this[k]=v},insertAdjacentHTML(){},replaceChildren(...items){this.options=items},children:[],getContext(){return {id}},clientWidth:400,clientHeight:225};
const window={addEventListener(){},drawAB(c,w,h,f,m){assert.equal(w,400);assert.equal(h,225);draws.push([c.id,m,f])}};
const state={queue:{index:1,maximum:6,status:'training'},age:2,hardware:{cpu:45,availableGiB:16,vram:1500,watts:60,gpu:10,temp:35},pairs:[],results:[]};
function add(index,kind,seed){
 const jobs=[0,1].map(i=>({steps:128000,iterations:20,status:'running',fps:10000}));
 const p={index,case:kind,seed,stage:'pilot',total:2000000,keys:[kind+'0-'+seed,kind+'1-'+seed],jobs,metrics:[[],[]],steps:[]};
 state.pairs.push(p);return p;
}
const s1=add(1,'cadence',7101),s2=add(2,'impact',7102);
function train(p,step){p.steps.push(step);for(const i of [0,1])p.metrics[i].push({steps:step,reward:.2+i,switch_hz:3+i,peak20_bw:4+i,length:21+i})}
const context={window,document:{getElementById:lookup},Option:class{constructor(label,key){this.label=label;this.key=key}},requestAnimationFrame(){},ResizeObserver:class{observe(){}},AbortController,setTimeout(){},clearTimeout(){},fetch:async path=>{requests.push(path);return {ok:true,json:async()=>path==='/status.json'?structuredClone(state):JSON.parse(fs.readFileSync('../../p3/archive/results/p3gait01/p3'+(path.includes('0-')?'a':'b')+'101/'+path.split('/').at(-1)))}}};
const script=fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0];
vm.createContext(context);
const run=s=>vm.runInContext(s,context);
run(script);
const wait=()=>new Promise(resolve=>setImmediate(resolve));
async function test(){
 await wait();
 const el=elements;
 const confirm=(id,t,m='both')=>{
  assert.equal(el.error.textContent,'');
  assert.equal(el.clipError.textContent,'');
  assert.equal(el.pair.value,String(id));assert.equal(el.step.value,String(t));
  assert.equal(draws.at(-1)[1],m);assert.equal(draws.at(-2)[1],m);
  assert.equal(draws.at(-1)[0],'scene1');
  assert.equal(draws.at(-2)[0],'scene0');
  assert.equal(draws.at(-1)[2].sample,draws.at(-2)[2].sample)
 };
 assert.equal(el.play.disabled,true);assert.equal(el.status.textContent,'Live training');
 train(s1,0);await run('poll()');await wait();confirm(1,0);
 train(s1,102400);await run('poll()');await wait();confirm(1,102400);
 assert.equal(el.metric0.value,'switch_hz');assert.equal(el.metric1.value,'reward');
 el.play.onclick();assert.equal(el.play.textContent,'Play');
 train(s1,2000000);await run('poll()');await wait();confirm(1,102400);
 el.scrub.value='199';el.scrub.oninput();
 assert.equal(draws.at(-1)[2].sample,995);
 el.follow.onclick();await wait();confirm(1,2000000);
 state.queue.index=2;state.results=[{seed:7101,matched:18,R0_hits:12,R1_hits:0,R1:{walking:16},passed:true}];
 train(s2,0);train(s2,102400);await run('poll()');await wait();confirm(2,102400);
 assert.equal(el.metric0.value,'peak20_bw');assert(el.results.innerHTML.includes('Pass'));
 el.pair.value='1';el.pair.onchange();await wait();confirm(1,2000000);
 el.step.value='0';el.step.onchange();await wait();confirm(1,0);
 for(const m of ['raw','b2','both']){
   el.mode.onclick({target:{closest(){return {dataset:{v:m}}}}});
   confirm(1,0,m);
 }
 el.tour.onclick();await wait();confirm(1,0);
 for(const [index,step] of [[1,102400],[1,2000000],[2,0],[2,102400]]){
  run('advance()');await wait();confirm(index,step)
 }
 state.age=34;await run('poll()');assert.equal(el.status.textContent,'Cached data');
 state.age=1;state.queue.status='done';await run('poll()');assert.equal(el.status.textContent,'Complete');
 console.log('Local VM test passed',draws.length,'draws',requests.length,'requests');
}
test().catch(e=>{console.error(e);process.exit(1)})
