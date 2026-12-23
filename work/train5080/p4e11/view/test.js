/* Development fixture. No server endpoints or remote activity. */
'use strict';
const vm=require('node:vm'),assert=require('node:assert/strict'),fs=require('node:fs');
const elements={},draws=[],requests=[];
const lookup=id=>elements[id]??={dataset:{},style:{},setAttribute(k,v){this[k]=v},insertAdjacentHTML(){},replaceChildren(...items){this.options=items},children:[],getContext(){return {id}},clientWidth:400,clientHeight:225};
const window={addEventListener(){},drawAB(c,w,h,f,m){assert.equal(w,400);assert.equal(h,225);draws.push([c.id,m,f])}};
const state={queue:{index:1,maximum:4,status:'training'},age:2,hardware:{cpu:45,availableGiB:16,vram:1500,watts:60,gpu:10,temp:35},pairs:[],results:[]};
function add(index,kind,seed){
 const jobs=[0,1].map(i=>({steps:10000000,iterations:1565,adam_steps:390650,kl:i?.01231:.02543,status:'running',fps:10000}));
 const p={index,case:kind,seed,stage:'repair',total:18000000,keys:[kind+'0-'+seed,kind+'1-'+seed],jobs,metrics:[[],[]],steps:[]};
 state.pairs.push(p);return p;
}
const s1=add(1,'heel',47401);
s1.phase='training';
function train(p,step){p.steps.push(step);for(const i of [0,1])p.metrics[i].push({steps:step,reward:.2+i,switch_hz:3+i,peak20_bw:4+i,landing_bw:3.4+i,step_hz:5.15,placement_m:.265,period_cv:.19,drag_l_s:.008,drag_r_s:.024,unloaded:.08,length:21+i,preview_full:step>10000000, right_ahead:step===10000000?null:i?.5:.96,left_ahead:step===10000000?null:i?.5:.04,
 lead_changes:i?19:0,step_r:.32,step_l:i?.30:-.23,step_asym:i?.0645:null,clear_l:i?.028:.004,clear_r:.04,
 pace:true,upright:true,ground:true,balanced:true,alternating:true,low_slip:true,drag_ok:true,period_ok:i===1,
 lead_ok:i===1,symmetry_ok:i===1,clearance_ok:i===1,stride_ok:i===1,gait:i===1,symptom:i?true:null,fast_short:i?true:null,heel_cm:step>10000000?6.5:null,pitch_deg:step>10000000?12:null,no_lower:step>10000000?.85:null})}
function clip(path){
 const steps=Number(path.match(/clip-(\d+)\./)[1]);
 const frames=Array.from({length:200},(_,j)=>{
   const lead=j%2?.35:-.35;
   const leg=x=>[[x,.4],[x,.13],[x,.13],[x+.2,.06]];
   return {legs:[leg(lead),leg(0)],contact:[true,false],speed:1.3,tilt:2.5,episode:1,sample:j*5}
 });
 return {fps:25,steps,seed:407000,frames};
}
const context={window,document:{getElementById:lookup},Option:class{constructor(label,key){this.label=label;this.key=key}},requestAnimationFrame(){},ResizeObserver:class{observe(){}},AbortController,setTimeout(){},clearTimeout(){},fetch:async path=>{requests.push(path);return {ok:true,json:async()=>path==='/status.json'?structuredClone(state):clip(path)}}};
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
 assert.equal(el.total.textContent,'0 / 4 checkpoints evaluated');
 train(s1,10000000);await run('poll()');await wait();confirm(1,10000000);
 train(s1,10006400);await run('poll()');await wait();confirm(1,10006400);
 assert.equal(el.progress0.style.width,'0%');
 assert(el.stats0.textContent.includes('ETA 13:20'));
 assert.equal(run('iterations(10006400)'),1566);
 assert.equal(run('iterations(18000000)'),2817);
 assert.equal(el.iters0.textContent,'1,565 / 2,817 iterations');
 assert.equal(el.steps0.textContent,'+10,000,000 / +18M steps');
 assert.equal(el.metric0.value,'no_lower');assert.equal(el.metric1.value,'step_hz');
 assert.equal(el.pair.options.length,1);
 assert.equal(el.updates0.textContent,'Extension 0.0% · 390,650 optimizer steps · KL 0.0254');
 assert.equal(el.updates1.textContent,'Extension 0.0% · 390,650 optimizer steps · KL 0.0123');
 el.svg0.getBoundingClientRect=()=>({left:0,width:450});
 el.svg0.onpointermove({clientX:20});
 assert(el.hint0.innerHTML.includes('H &nbsp;') && el.hint0.innerHTML.includes('V3 &nbsp;'));
 assert(el.pair.options[0].label.includes('Persistent toe support'));
 assert(el.lead0.innerHTML.includes('#e46618'));assert(el.lead1.innerHTML.includes('#287cc8'));
 assert(el.tests.innerHTML.includes('Alternating lead'));
 assert(el.tests.innerHTML.includes('H Miss · 0 changes'));
 assert(el.tests.innerHTML.includes('V3 Pass · 19 changes'));
 assert(el.tests.innerHTML.includes('V3 Pass · L/R 30.0 / 32.0 cm'));
 assert(el.tests.innerHTML.includes('V3 Pass · L/R 2.8 / 4.0 cm'));
 assert(el.scale1.textContent.includes('50.0%'));
 assert.equal(el.walk0.textContent,'Walk miss');
 assert.equal(el.fault0.textContent,'Faults unscored');
 assert.equal(el.walk1.textContent,'Walk pass');
 assert.equal(el.fault1.textContent,'Toe yes · Rapid yes');
 assert(el.target1.textContent.includes('26.5 cm'));
 assert(el.measures1.textContent.includes('85.0%'));assert(el.measures1.textContent.includes('12.0°'));
 assert(el.instant1.textContent.includes('7.0 / 7.0 cm'));
 assert(el.tests.innerHTML.includes('H Pass · L/R 8 / 24 ms'));
 assert(el.tests.innerHTML.includes('V3 Pass · 19.0% CV'));
 assert(el.scale0.textContent.includes('96.0%'));
 assert.equal(run('view.metrics[1][1].step_asym'),6.45);
 assert.equal(run('view.metrics[0][1].step_asym'),null);
 assert.equal(run('view.metrics[1][1].stride_ok'),1);
 assert.equal(run('view.metrics[1][1].gait'),1);
 assert.equal(run("leadCm({legs:[[[0],[.5],[0],[.7]],[[0],[.1],[0],[.1]]]})"),50);
 el.play.onclick();assert.equal(el.play.textContent,'Play');
 train(s1,12000000);await run('poll()');await wait();confirm(1,10006400);
 el.scrub.value='199';el.scrub.oninput();
 assert.equal(draws.at(-1)[2].sample,995);
 el.follow.onclick();await wait();confirm(1,12000000);
 for(const job of s1.jobs)Object.assign(job,{steps:12000000,iterations:1878,adam_steps:468780});
 state.queue.completed=1;
 state.results={results:[{seed:47401,stage:'repair',steps:12000000,case:'heel',R0:{walking:19,full:19,symptom_n:6,eligible_baseline:true,checks:{lead_ok:20,symmetry_ok:18,clearance_ok:20,gait:19}},matched:16,R0_hits:5,R1_hits:4,passed:false,R1:{walking:16,full:19,symptom_n:4,eligible_baseline:false,checks:{lead_ok:18,symmetry_ok:17,clearance_ok:19,gait:16}}}]};
 state.results.history=[{steps:10000000,R0:{walking:18,symptom_n:9,fast_n:10},R1:{walking:18,symptom_n:9,fast_n:10}},{...state.results.results[0]}];
 await run('poll()');await wait();confirm(1,12000000);
 assert(el.results.innerHTML.includes('6/19'));assert(el.results.innerHTML.includes('4/16'));
 assert.equal(el.progress1.style.width,'25%');
 for(const n of [10,12,14,16,18])assert(el.results.innerHTML.includes('+'+n+',000,000'));
 assert.equal(el.allChecks.textContent,'Evaluated walks · H 19/20 at 12M · V3 16/20 at 12M');
 for(const n of [18,17,19])assert(el.tests.innerHTML.includes('V3 eval '+n+'/20'));
 el.trace1.onclick({clientX:350,currentTarget:{getBoundingClientRect:()=>({left:100,width:500})}});
 assert.equal(draws.at(-1)[2].sample,500);assert.equal(el.play.textContent,'Play');
 assert.equal(el.position1.style.left,el.mark0.style.left);
 el.step.value='10000000';el.step.onchange();await wait();confirm(1,10000000);
 assert(el.allChecks.textContent.includes('H 18/20 at 10M'));
 assert.equal(el.measures1.textContent,'');
 for(const m of ['raw','b2','both']){
   el.mode.onclick({target:{closest(){return {dataset:{v:m}}}}});
   confirm(1,10000000,m);
 }
 el.tour.onclick();await wait();confirm(1,10000000);
 for(const t of [10006400,12000000]){run('advance()');await wait();confirm(1,t)}
 run('advance()');await wait();
 confirm(1,12000000);
 state.results.results[0]={steps:14000000,case:'heel',seed:47401,R1:null,R0:{steps:14000000,walking:0,symptom_n:0}};
 state.results.history.push({...state.results.results[0]});
 state.results.results[0].R1={steps:12000000,walking:16,symptom_n:4};
 train(s1,18000000);
 await run('poll()');await wait();confirm(1,18000000);
 assert(el.results.innerHTML.includes('6/19'));assert(el.results.innerHTML.includes('4/16'));
 assert(el.allChecks.textContent.includes('H 0/20 at 14M'));
 assert(!el.allChecks.textContent.includes('V3 16/20 at 14M'));
 assert(!el.results.innerHTML.includes('0/0'));
 el.results.onclick({target:{closest:()=>({dataset:{step:'12000000'}})}});
 await wait();confirm(1,12000000);
 assert(el.allChecks.textContent.includes('H 19/20 at 12M'));
 el.follow.onclick();await wait();confirm(1,18000000);
 state.age=34;await run('poll()');assert.equal(el.status.textContent,'Cached data');
 state.age=1;state.results.heldout={source:{walking:18,symptom_n:18,fast_n:0},R0:{walking:12,symptom_n:4,fast_n:3},R1:{walking:17,symptom_n:2,fast_n:0}};
 for(const job of s1.jobs)Object.assign(job,{steps:18000000,iterations:2817,adam_steps:703170,status:'done'});
 state.queue.status='done';state.queue.completed=4;
 await run('poll()');assert.equal(el.status.textContent,'Complete');
 assert(el.results.innerHTML.includes('Held-out · +10M')&&el.results.innerHTML.includes('0/17'));
 assert(el.results.innerHTML.includes('Held-out · +18M')&&el.results.innerHTML.includes('18/18'));
 assert(!el.results.innerHTML.includes('C · +0'));
 assert.equal(el.ram.textContent,'16.0 GiB');
 assert.equal(el.temp.textContent,'35 °C');
 assert.equal(el.gpu.textContent,'10%');
 assert(el.results.innerHTML.includes('3/12')&&el.results.innerHTML.includes('4/12'));
 assert.equal(el.total.textContent,'4 / 4 checkpoints evaluated');assert.equal(el.fill.style.width,'100%');
 confirm(1,18000000);
 assert.equal(el.progress0.style.width,'100%');
 assert(el.updates0.textContent.includes('703,170 optimizer steps'));
 console.log('Local VM test passed',draws.length,'draws',requests.length,'requests');
}
test().catch(e=>{console.error(e);process.exit(1)})
