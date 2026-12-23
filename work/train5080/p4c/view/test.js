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
const s1=add(1,'cadence',7201),s2=add(2,'impact',7202);
for(let i=3;i<7;i++){
 const p=add(i,i%2?'cadence':'impact',i===3?8201:i===4?8202:i===5?9201:9202);
 p.total=10000000;p.stage='validation';p.jobs=[{},{}];
}
function train(p,step){p.steps.push(step);for(const i of [0,1])p.metrics[i].push({steps:step,reward:.2+i,switch_hz:3+i,peak20_bw:4+i,length:21+i,preview_full:step>0, right_ahead:step===0?null:i?.5:.96,left_ahead:step===0?null:i?.5:.04,
 lead_changes:i?19:0,step_r:.32,step_l:i?.30:-.23,step_asym:i?.0645:null,clear_l:i?.028:.004,clear_r:.04,
 pace:true,upright:true,ground:true,balanced:true,alternating:true,low_slip:true,rate_ok:true,load_ok:i===0,
 lead_ok:i===1,symmetry_ok:i===1,clearance_ok:i===1,stride_ok:i===1,gait:false})}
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
 assert.equal(el.metric0.value,'switch_hz');assert.equal(el.metric1.value,'right_ahead');
 assert.equal(el.pair.options.length,6);assert(el.pair.options[5].label.includes('Queued'));
 assert(el.lead0.innerHTML.includes('#e46618'));assert(el.lead1.innerHTML.includes('#287cc8'));
 assert(el.tests.innerHTML.includes('Alternating lead'));
 assert(el.tests.innerHTML.includes('R0 Miss · 0 changes'));
 assert(el.tests.innerHTML.includes('R1 Pass · 19 changes'));
 assert(el.tests.innerHTML.includes('R1 Pass · L/R 30.0 / 32.0 cm'));
 assert(el.tests.innerHTML.includes('R1 Pass · L/R 2.8 / 4.0 cm'));
 assert(el.scale1.textContent.includes('50.0%'));
 assert(el.scale0.textContent.includes('96.0%'));
 assert.equal(run('view.metrics[1][1].step_asym'),6.45);
 assert.equal(run('view.metrics[0][1].step_asym'),null);
 assert.equal(run('view.metrics[1][1].stride_ok'),1);
 assert.equal(run('view.metrics[1][1].gait'),0);
 assert.equal(run("leadCm({legs:[[[0],[.5],[0],[.7]],[[0],[.1],[0],[.1]]]})"),50);
 el.play.onclick();assert.equal(el.play.textContent,'Play');
 train(s1,2000000);await run('poll()');await wait();confirm(1,102400);
 el.scrub.value='199';el.scrub.oninput();
 assert.equal(draws.at(-1)[2].sample,995);
 el.follow.onclick();await wait();confirm(1,2000000);
 state.queue.index=2;state.results=[{seed:7201,matched:18,R0_hits:12,R1_hits:0,R1:{walking:16,checks:{lead_ok:18,symmetry_ok:17,clearance_ok:19,gait:16}},passed:true}];
 train(s2,0);train(s2,102400);await run('poll()');await wait();confirm(2,102400);
 assert.equal(el.metric0.value,'peak20_bw');assert(el.results.innerHTML.includes('Pass'));
 el.pair.value='1';el.pair.onchange();await wait();confirm(1,2000000);
 assert.equal(el.allChecks.textContent,'R1 walking · 16/20 starts passed');
 assert(el.tests.innerHTML.includes('R1 eval 18/20'));
 assert(el.tests.innerHTML.includes('R1 eval 17/20'));
 assert(el.tests.innerHTML.includes('R1 eval 19/20'));
 el.trace1.onclick({clientX:350,currentTarget:{getBoundingClientRect:()=>({left:100,width:500})}});
 assert.equal(draws.at(-1)[2].sample,500);assert.equal(el.play.textContent,'Play');
 assert.equal(el.position1.style.left,el.mark0.style.left);
 el.step.value='0';el.step.onchange();await wait();confirm(1,0);
 for(const m of ['raw','b2','both']){
   el.mode.onclick({target:{closest(){return {dataset:{v:m}}}}});
   confirm(1,0,m);
 }
 el.tour.onclick();await wait();confirm(1,0);
 for(const [index,step] of [[1,102400],[1,2000000],[2,0],[2,102400]]){
  run('advance()');await wait();confirm(index,step)
 }
 el.pair.value='3';el.pair.onchange();await wait();
 assert.equal(el.play.disabled,true);assert.equal(el.waiting0.textContent,'Pair queued');
 state.queue.index=3;train(state.pairs[2],0);await run('poll()');await wait();confirm(3,0);
 state.age=34;await run('poll()');assert.equal(el.status.textContent,'Cached data');
 state.age=1;state.queue.status='done';await run('poll()');assert.equal(el.status.textContent,'Complete');
 console.log('Local VM test passed',draws.length,'draws',requests.length,'requests');
}
test().catch(e=>{console.error(e);process.exit(1)})
