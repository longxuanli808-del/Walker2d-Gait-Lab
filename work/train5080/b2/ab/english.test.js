
'use strict';
const $=id=>document.getElementById(id),set=(id,s)=>$(id).textContent=s;
const fmt=n=>Number.isFinite(n)?Math.round(n).toLocaleString('en-US'):'—',dec=(n,d=1)=>Number.isFinite(n)?n.toFixed(d):'—';
const groups=['A','B'];
for(const k of groups){
 $('players').insertAdjacentHTML('beforeend',`<article data-side="${k}">
 <div class="row title"><div class="group"><div class="letter">${k}</div>
 <div><h2>${k==='A'?'Original reward':'Gait-shaped reward'}</h2><div class="desc">${k==='A'?'Default Walker2d-v5 objective':'1.30 m/s target · Upright, alternating gait'}</div></div></div>
 <div class="progress"><div class="percent" id="pc${k}">—</div><small id="train${k}">Waiting</small></div></div>
 <div class="rail"><i id="bar${k}"></i></div>
 <div class="window"><canvas id="scene${k}" width="960" height="540" aria-label="${k} gait replay"></canvas><div class="wait" id="wait${k}">Waiting for both clips</div><div class="reset" id="reset${k}" hidden>Episode reset</div></div>
 <div class="live">${['Episode','Speed (m/s)','Torso tilt','Foot contact'].map((t,j)=>`<div><small>${t}</small><b class="${j===3?'contact':''}" id="l${k}${j}">—</b></div>`).join('')}</div>
 </article>`);
 $('metrics').insertAdjacentHTML('beforeend',`<article data-side="${k}">
 <div class="row head"><b>${k} · Latest evaluation</b><small id="ms${k}">Awaiting results</small></div>
 <div class="measure">${['Mean speed (m/s)','Time airborne','Mean |tilt|','Full 8 s episodes'].map((t,j)=>`<div><small>${t}</small><b id="m${k}${j}">—</b></div>`).join('')}</div>
 </article>`)
}
const archive=window.AB_ARCHIVE,cache=new Map(),seek=$('seek'),picker=$('stepPicker');
let state=null,pair=null,following=true,playing=true,time=0,last=0,frame=-1,rate=1,mode='both',request=0,pending=null,error='';
const labels={running:'Training',waiting:'Waiting',evaluating:'Evaluating',done:'Complete',failed:'Interrupted'};
function warning(msg){$('warning').hidden=!msg;set('warning',msg)}
function updateButtons(){
 $('play').disabled=seek.disabled=!pair;
 $('icon').setAttribute('d',playing?'M3 2h4v12H3zm7 0h4v12h-4z':'M3 1L15 8 3 15Z');
 set('playText',playing?'Pause':'Play');
 $('follow').setAttribute('aria-pressed',String(following))
}
function resize(){
 for(const k of groups){
  const c=$('scene'+k),dpr=Math.min(2,window.devicePixelRatio||1);
  c.width=Math.round(c.clientWidth*dpr);c.height=Math.round(c.clientHeight*dpr)
 }
 frame=-1;draw()
}
function draw(){
 if(!pair)return;
 const i=Math.min(pair.A.frames.length-1,Math.floor(time*pair.A.fps+1e-6));
 if(i===frame)return;frame=i;seek.value=i;
 set('clock',dec(i/pair.A.fps,2)+' / '+dec(pair.A.frames.length/pair.A.fps,2)+' s');
 for(const k of groups){
  const c=$('scene'+k),f=pair[k].frames[i],feet=f.contact;
  try{window.drawAB(c.getContext('2d'),c.width,c.height,f,mode)}
  catch(e){warning('Render error. '+e.message);return}
  const label=feet?.length===2?(feet[0]?(feet[1]?'Both':'Right'):(feet[1]?'Left':'Airborne')):'—';
  const tilt=Number.isFinite(f.tilt)?(Math.abs(f.tilt)<.05?'Upright':(f.tilt<0?'Back ':'Fwd ')+dec(Math.abs(f.tilt))+'°'):'—';
  [fmt(f.episode),dec(f.speed,2),tilt,label].forEach((v,j)=>set('l'+k+j,v));
  $('reset'+k).hidden=pair[k].frames[Math.max(0,i-8)].episode===f.episode;
  $('wait'+k).hidden=true
 }
}
function tick(t){
 requestAnimationFrame(tick);
 if(playing&&pair){
  if(last)time=(time+Math.min(150,t-last)*rate/1000)%(pair.A.frames.length/pair.A.fps);
  draw()
 }
 last=t
}
async function get(path){
 const response=await fetch(path,{cache:'no-store',signal:AbortSignal.timeout(15000)});
 if(!response.ok)throw Error('HTTP '+response.status);
 return response.json()
}
async function pick(k,force=false){
 if(!Number.isFinite(k)||(!force&&(pending===k||pair?.steps===k)))return;
 pending=k;const tag=++request;
 try{
  const data=cache.get(k)||(archive?archive.clips[k]:await get('clip-'+k+'.json'));
  if(data?.steps!==k||groups.some(a=>!data[a]?.frames?.length||data[a].steps!==k||!(data[a].fps>0))||
    data.A.fps!==data.B.fps||data.A.frames.length!==data.B.frames.length)throw Error('Awaiting matching clips');
  cache.set(k,data);if(tag!==request)return;
  pair=data;frame=-1;time=0;last=0;seek.max=pair.A.frames.length-1;picker.value=String(k);
  set('source','Replay · '+fmt(k)+' steps');error='';warning('');updateButtons();draw()
 }catch(e){
  if(tag!==request)return;error='Unable to load step '+fmt(k)+'. '+e.message;warning(error);
  if(pair)picker.value=String(pair.steps)
 }finally{if(tag===request)pending=null}
}
function sync(s){
 state=s;const paused=s.cached&&s.status!=='done';
 const label=s.status==='failed'?'Interrupted':archive?'Offline replay':paused?'Cached replay':labels[s.status]||'Waiting';
 set('status',label);
 $('status').className=paused||s.status==='failed'?'alert':!archive&&['running','evaluating'].includes(s.status)?'active':'';
 for(const k of groups){
  const sample=s[k]||{},v=sample.metrics,pc=100*sample.steps/(s.total||1e7);
  $('bar'+k).style.width=Math.max(0,Math.min(pc||0,100))+'%';
  set('pc'+k,(labels[sample.status]||'Waiting')+' · '+(Number.isFinite(pc)?(pc>=100?'100':Math.min(99.9,pc).toFixed(1))+'%':''));
  set('train'+k,fmt(sample.steps)+' steps · '+fmt(sample.fps)+' steps/s');
  set('ms'+k,v&&Number.isFinite(v.steps)?fmt(v.steps)+' steps · '+fmt(v.n)+' episodes':'Awaiting results');
  [dec(v?.speed,2),Number.isFinite(v?.flight)?dec(v.flight*100)+'%':'—',Number.isFinite(v?.tilt)?dec(v.tilt)+'°':'—',
   Number.isFinite(v?.completion)&&v.n?v.completion+' / '+v.n:'—'].forEach((val,j)=>set('m'+k+j,val))
 }
 const list=(s.clips||[]).filter(k=>Number.isFinite(k)&&(!archive||archive.clips[k])).sort((a,b)=>a-b);
 if(list.length&&picker.dataset.ids!==list.join()){
  picker.dataset.ids=list.join();
  picker.replaceChildren(...list.map(k=>new Option(k===0?'Untrained · 0 steps':fmt(k)+' steps',String(k))));
  picker.disabled=false;picker.value=String(pair?.steps??list.at(-1))
 }
 warning(s.status==='failed'?'Training stopped. Check the run log.':error);
 if(following&&list.length)pick(list.at(-1));
}
$('play').onclick=()=>{playing=!playing;if(!playing)following=false;updateButtons()};
$('follow').onclick=()=>{following=!following;if(following){playing=true;if(state)sync(state)}updateButtons()};
picker.onchange=()=>{following=false;playing=true;updateButtons();pick(+picker.value,true)};
seek.oninput=()=>{if(pair){playing=false;following=false;time= +seek.value/pair.A.fps;draw();updateButtons()}};
for(const id of ['rates','mode'])$(id).onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 for(const x of $(id).children)x.setAttribute('aria-pressed',String(x===b));
 if(id==='rates')rate=Number(b.dataset.v);else{mode=b.dataset.v;frame=-1;draw()}
};
async function poll(){
 try{sync(archive?archive.state:await get('state.json'))}
 catch(e){set('status',pair?'Cached replay':'Connecting');$('status').className='alert';warning('Unable to load data. '+e.message+(archive?'':'. Retrying.'))}
 if(!archive)setTimeout(poll,2000)
}
new ResizeObserver(resize).observe($('sceneA'));
window.addEventListener('ab-ready',resize);resize();updateButtons();requestAnimationFrame(tick);poll();
