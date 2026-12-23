/* Development fixture. No server endpoints or remote activity. */
'use strict';
const vm=require('node:vm'),assert=require('node:assert/strict'),fs=require('node:fs');
const elements={},draws=[],requests=[];
const lookup=id=>elements[id]??={dataset:{},style:{},setAttribute(k,v){this[k]=v},insertAdjacentHTML(){},replaceChildren(...items){this.options=items},children:[],getContext(){return {id}},clientWidth:400,clientHeight:225};
const window={addEventListener(){},drawAB(c,w,h,f,m){assert.equal(w,400);assert.equal(h,225);draws.push([c.id,m,f])}};
const state={queue:{index:1,maximum:4,status:'training'},age:2,hardware:{cpu:45,availableGiB:16,vram:1500,watts:60,gpu:10,temp:35},pairs:[],results:[]};
function add(index,kind,seed){
 const jobs=[0,1].map(i=>({steps:128000,iterations:20,status:'running',fps:10000}));
 const p={index,case:kind,seed,stage:'pilot',total:2000000,keys:[kind+'0-'+seed,kind+'1-'+seed],jobs,metrics:[[],[]],steps:[]};
 state.pairs.push(p);return p;
}
const s1=add(1,'cadence',47401),s2=add(2,'cadence',48401);
s2.stage='replication';s2.total=2000000;
const s3=add(3,'cadence',49401),s4=add(4,'cadence',50401);
for(const p of [s3,s4]){
 p.total=10000000;p.stage='validation';p.jobs=[{},{}];
}
function train(p,step){p.steps.push(step);for(const i of [0,1])p.metrics[i].push({steps:step,reward:.2+i,switch_hz:3+i,peak20_bw:4+i,landing_bw:3.4+i,step_hz:5.15,placement_m:.265,period_cv:.19,drag_l_s:.008,drag_r_s:.024,unloaded:.08,length:21+i,preview_full:step>0, right_ahead:step===0?null:i?.5:.96,left_ahead:step===0?null:i?.5:.04,
 lead_changes:i?19:0,step_r:.32,step_l:i?.30:-.23,step_asym:i?.0645:null,clear_l:i?.028:.004,clear_r:.04,
 pace:true,upright:true,ground:true,balanced:true,alternating:true,low_slip:true,drag_ok:true,period_ok:i===1,
 lead_ok:i===1,symmetry_ok:i===1,clearance_ok:i===1,stride_ok:i===1,gait:i===1,symptom:i?true:null})}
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
 assert(el.total.textContent.includes('/ 48M steps maximum'));
 train(s1,0);await run('poll()');await wait();confirm(1,0);
 train(s1,102400);await run('poll()');await wait();confirm(1,102400);
 assert.equal(el.metric0.value,'step_hz');assert.equal(el.metric1.value,'placement_m');
 assert.equal(el.pair.options.length,4);assert(el.pair.options[3].label.includes('Conditional'));
 assert(el.pair.options[1].label.includes('Replication · 2M per arm · Queued'));
 assert(el.lead0.innerHTML.includes('#e46618'));assert(el.lead1.innerHTML.includes('#287cc8'));
 assert(el.tests.innerHTML.includes('Alternating lead'));
 assert(el.tests.innerHTML.includes('R0 Miss · 0 changes'));
 assert(el.tests.innerHTML.includes('R1 Pass · 19 changes'));
 assert(el.tests.innerHTML.includes('R1 Pass · L/R 30.0 / 32.0 cm'));
 assert(el.tests.innerHTML.includes('R1 Pass · L/R 2.8 / 4.0 cm'));
 assert(el.scale1.textContent.includes('50.0%'));
 assert.equal(el.walk0.textContent,'Walk miss');
 assert.equal(el.fault0.textContent,'Fault unscored');
 assert.equal(el.walk1.textContent,'Walk pass');
 assert.equal(el.fault1.textContent,'Fault present');
 assert(el.target1.textContent.includes('26.5 cm'));
 assert(el.tests.innerHTML.includes('R0 Pass · L/R 8 / 24 ms'));
 assert(el.tests.innerHTML.includes('R1 Pass · 19.0% CV'));
 assert(el.scale0.textContent.includes('96.0%'));
 assert.equal(run('view.metrics[1][1].step_asym'),6.45);
 assert.equal(run('view.metrics[0][1].step_asym'),null);
 assert.equal(run('view.metrics[1][1].stride_ok'),1);
 assert.equal(run('view.metrics[1][1].gait'),1);
 assert.equal(run("leadCm({legs:[[[0],[.5],[0],[.7]],[[0],[.1],[0],[.1]]]})"),50);
 el.play.onclick();assert.equal(el.play.textContent,'Play');
 train(s1,2000000);await run('poll()');await wait();confirm(1,102400);
 el.scrub.value='199';el.scrub.oninput();
 assert.equal(draws.at(-1)[2].sample,995);
 el.follow.onclick();await wait();confirm(1,2000000);
 state.queue.index=2;state.results=[{seed:47401,stage:'pilot',case:'cadence',R0:{walking:19,checks:{lead_ok:20,symmetry_ok:18,clearance_ok:20,gait:19}},matched:16,R0_hits:4,R1_hits:0,R1:{walking:16,checks:{lead_ok:18,symmetry_ok:17,clearance_ok:19,gait:16}},passed:false}];
 train(s2,0);train(s2,102400);await run('poll()');await wait();confirm(2,102400);
 assert.equal(el.metric0.value,'step_hz');assert(el.results.innerHTML.includes('Miss'));
 assert(el.pair.options[1].label.includes('Replication · 2M'));
 assert.equal(el.decision.textContent,'Endpoint test pending');
 assert(el.now.textContent.includes('Replication'));
 assert.equal(run('omissions({R0:{walking:18},R1:{walking:20},matched:10,R0_hits:4,R1_hits:0,gates:{lower_rate:false,longer_placement:false,no_new_impacts:false}})'), 'Cadence reduction below 0.5 steps/s · Placement gain below 5 cm · New hard landing');
 assert(el.iters0.textContent.includes('313'));
 assert(el.results.innerHTML.includes('R0 events below 30%'));
 el.pair.value='1';el.pair.onchange();await wait();confirm(1,2000000);
 assert.equal(el.allChecks.textContent,'Walking · R0 19/20 · R1 16/20');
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
 assert.equal(el.play.disabled,true);assert.equal(el.waiting0.textContent,'Waiting for both 2M pairs to pass');
 state.queue.skipped={'3':'Both 2M pairs must pass.','4':'Both 2M pairs must pass.'};
 state.results.push({seed:48401,case:'cadence',stage:'replication',R0:{walking:1},R1:{walking:0},R0_hits:0,R1_hits:0,matched:0,passed:false});
 await run('poll()');await wait();
 assert(el.decision.textContent.includes('Skipped · Both 2M pairs must pass.'));
 assert.equal(el.play.disabled,true);
 assert(el.results.innerHTML.includes('0 matched starts'));
 assert(el.pair.options[3].label.includes('Skipped'));
 assert.equal(el.waiting0.textContent,'Pair skipped');
 assert.equal(el.iters1.textContent,'Skipped');
 el.follow.onclick();await wait();confirm(2,102400);
 state.age=34;await run('poll()');assert.equal(el.status.textContent,'Cached data');
 const finish=p=>{for(const job of p.jobs)Object.assign(job,{steps:p.total,iterations:p.total/2000000*313,status:'done'})};
 finish(s1);finish(s2);
 state.age=1;state.queue.index=2;state.queue.status='done';await run('poll()');assert.equal(el.status.textContent,'Complete');
 assert(el.now.textContent.includes('2 skipped'));
 assert.equal(el.total.textContent,'8M / 8M steps');assert.equal(el.fill.style.width,'100%');
 confirm(2,102400);
 // Both short runs must succeed to enter validation.
 state.queue.status='training';state.queue.index=3;
 state.queue.skipped={};
 state.results.splice(1);state.results[0].R0_hits=10;state.results[0].passed=true;
 state.results.push({...state.results[0],stage:'replication',seed:48401});
 train(s3,0);await run('poll()');await wait();confirm(3,0);
 train(s3,102400);await run('poll()');await wait();confirm(3,102400);
 assert.equal(el.metric0.value,'step_hz');assert.equal(el.metric1.value,'placement_m');
 assert(!el.pair.options[1].label.includes('Skipped'));
 assert(el.pair.options[2].label.includes('Validation · 10M'));
 assert(el.target1.textContent.includes('26.5 cm'));
 assert(el.results.innerHTML.includes('Pass'));
 assert(el.total.textContent.includes('/ 48M steps maximum'));
 finish(s3);
 state.queue.skipped['4']='First validation failed. Cannot qualify.';
 state.results.push({seed:49401,case:'cadence',stage:'validation',R0:{walking:18},R1:{walking:17},R0_hits:9,R1_hits:1,matched:16,passed:false,gates:{no_new_impacts:false}});
 state.results={results:state.results,verdict:{cadence:'NOT QUALIFIED'}};
 state.queue.status='done';await run('poll()');await wait();confirm(3,102400);
 assert.equal(el.total.textContent,'28M / 28M steps');assert.equal(el.fill.style.width,'100%');
 assert(el.decision.textContent.includes('New hard landing'));
 assert(el.results.innerHTML.includes('First validation failed. Cannot qualify.'));
 assert(el.summary.textContent.includes('not qualified'));
 // Successful validations still require motion review.
 state.queue.index=4;state.queue.skipped={};
 const rows=state.results.results;
 rows[2].gates.no_new_impacts=true;rows[2].passed=true;
 rows.push({...rows[2],seed:50401});
 state.results.verdict.cadence='MOTION REVIEW REQUIRED';
 train(s4,10000000);finish(s4);await run('poll()');await wait();confirm(4,10000000);
 assert.equal(el.total.textContent,'48M / 48M steps');assert.equal(el.fill.style.width,'100%');
 assert(el.summary.textContent.includes('motion review required'));
 assert.equal(el.iters0.textContent,'1,565 / 1,565 iterations');
 assert.equal(el.now.textContent,'Queue complete · 4 scored · 0 skipped');
 console.log('Local VM test passed',draws.length,'draws',requests.length,'requests');
}
test().catch(e=>{console.error(e);process.exit(1)})
