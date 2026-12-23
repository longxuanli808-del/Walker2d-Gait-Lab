
'use strict';
const $=id=>document.getElementById(id),set=(id,text)=>$(id).textContent=text;
const fmt=n=>n.toLocaleString('en-US');
const groups=['a','b'];
const bundle=JSON.parse($('bundle').textContent),seed=$('seed'),step=$('step'),seek=$('seek');
let pairs=[],current=null,loading='',serial=0,following=true,playing=true,mode='both',speed=1,elapsed=0,last=0,frame=-1,complete=!!bundle;
for(const k of groups){
 const label=k.toUpperCase();
 $('players').insertAdjacentHTML('beforeend',`<article data-arm="${k}">
 <div class="group title"><div class="letter">${label}</div><div><h2>${k==='a'?'Original reward':'Gait-shaped reward'}</h2><div class="desc">${k==='a'?'Default Walker2d-v5 objective':'1.30 m/s target · Upright, alternating gait'}</div></div></div>
 <div class="window"><canvas id="scene${k}" width="960" height="540" aria-label="Policy ${label} gait replay"></canvas><div class="wait" id="wait${k}">Waiting for both clips</div><div class="reset" id="reset${k}" hidden>Episode reset</div></div>
 <div class="instant">${['Episode','Velocity (m/s)','Torso tilt','Foot contact'].map((t,i)=>`<div><small>${t}</small><b class="${i===3?'contact':''}" id="v${k}${i}">—</b></div>`).join('')}</div>
 <div class="strips"><small>Left<br>Right</small><div class="signal" aria-label="Sampled left and right foot contact"><svg id="left${k}" viewBox="0 0 200 1" preserveAspectRatio="none" fill="var(--left)"></svg><svg id="right${k}" viewBox="0 0 200 1" preserveAspectRatio="none" fill="var(--right)"></svg><div class="bar" hidden id="bar${k}"></div></div></div>
 </article>`);
}
function warning(text){set('warning',text);$('warning').hidden=!text}
function status(text,kind=''){set('status',text);$('status').className=kind}
function controls(){
 $('play').disabled=seek.disabled=!current;
 $('follow').disabled=!pairs.length;
 $('icon').setAttribute('d',playing?'M3 2h4v12H3zm7 0h4v12h-4z':'M3 1L15 8 3 15Z');
 set('playText',playing?'Pause':'Play');
 set('follow',complete?'Latest pair':'Follow latest');
 $('follow').setAttribute('aria-pressed',String(following));
}
function repaint(){
 for(const k of groups){
  const c=$('scene'+k),density=Math.min(2,window.devicePixelRatio||1);
  c.width=Math.max(1,Math.round(c.clientWidth*density));
  c.height=Math.max(1,Math.round(c.clientHeight*density));
 }
 frame=-1;draw();
}
function strips(k){
 const frames=current.clips[k].frames;
 for(const [name,index] of [['left',1],['right',0]]){
   const runs=[];
   for(let j=0;j<frames.length;j++){
    if(!frames[j].contact[index])continue;
    const start=j;
    while(frames[j+1]?.contact[index])j++;
    runs.push('<rect x="'+start+'" width="'+(j-start+1)+'" height="1"/>');
   }
   $(name+k).innerHTML=runs.join('');
 }
 $('bar'+k).hidden=false;
}
function draw(){
 if(!current)return;
 const i=Math.min(199,Math.floor(elapsed*25+1e-6));
 if(i===frame)return;
 frame=i;seek.value=i;
 set('clock',(i/25).toFixed(2)+' / 8.00 s');
 for(const k of groups){
  const c=$('scene'+k),frames=current.clips[k].frames;
  const f=frames[i],feet=f.contact;
  try{window.drawAB(c.getContext('2d'),c.width,c.height,f,mode)}
  catch(e){warning('Unable to draw the replay. '+e.message);return}
  const tilt=Math.abs(f.tilt)<.05?'Upright':(f.tilt<0?'Back ':'Fwd ')+Math.abs(f.tilt).toFixed(1)+'°';
  const label=feet[0]?(feet[1]?'Both':'Right'):(feet[1]?'Left':'Airborne');
  [f.episode,f.speed.toFixed(2),tilt,label].forEach((value,j)=>set('v'+k+j,value));
  $('bar'+k).style.left=((i+.5)*.5)+'%';
  $('reset'+k).hidden=frames[Math.max(0,i-8)].episode===f.episode;
  $('wait'+k).hidden=true;
 }
}
function tick(t){
 if(playing&&current){
  if(last)elapsed=(elapsed+Math.min(150,t-last)*speed/1000)%8;
  draw();
 }
 last=t;
 requestAnimationFrame(tick);
}
function options(box,values,chosen){
 const stamp=values.join(',');
 if(box.dataset.list!==stamp){
   box.replaceChildren(...values.map(n=>new Option(box===step?fmt(n):String(n),String(n))));
   box.dataset.list=stamp;
 }
 box.value=String(chosen);box.disabled=false;
}
function choices(s,t){
 const entry=pairs.find(p=>p.seed===s);
 if(!entry)return;
 options(seed,pairs.map(p=>p.seed),s);
 options(step,entry.steps,t);
}
async function get(path){
 const controller=new AbortController();
 const timer=setTimeout(()=>controller.abort(),12000);
 try{
  const res=await fetch(path,{cache:'no-store',signal:controller.signal});
  if(!res.ok)throw Error('HTTP '+res.status);
  return await res.json();
 }finally{clearTimeout(timer)}
}
async function pick(s,t){
 const key=s+'/'+t;
 if(loading===key)return;
 const ticket=++serial;
 choices(s,t);
 loading=key;
 set('source','Loading matched clips…');
 try{
  const clips=bundle?bundle.clips[key]:Object.fromEntries(await Promise.all(groups.map(async k=>[k,await get('p3'+k+s+'/clip-'+t+'.json')])));
  if(ticket!==serial)return;
  if(!clips||groups.some(k=>clips[k]?.steps!==t||clips[k].fps!==25||clips[k].frames?.length!==200)||clips.a.seed!==clips.b.seed)throw Error('The clips do not match.');
  current={key,s,t,clips};
  elapsed=last=0;frame=-1;
  for(const k of groups)strips(k);
  warning('');controls();draw();
  set('source','Independent evaluation clip · 8 s');
 }catch(e){
  if(ticket!==serial)return;
  if(current){choices(current.s,current.t);set('source','Independent evaluation clip · 8 s')}
  else set('source','Waiting for paired clips');
  warning('Unable to load the selected pair. '+e.message);
 }finally{if(ticket===serial)loading=''}
}
function latest(force){
 if(!pairs.length)return;
 const p=pairs[pairs.length-1],s=p.seed,t=p.steps[p.steps.length-1];
 if(!force&&current?.key===s+'/'+t){choices(s,t);return}
 return pick(s,t);
}
function manual(){following=false;playing=true;controls()}
seed.onchange=()=>{
 manual();
 const p=pairs.find(q=>q.seed===Number(seed.value));
 if(p)pick(p.seed,p.steps.includes(Number(step.value))?Number(step.value):p.steps[p.steps.length-1]);
};
step.onchange=()=>{manual();pick(Number(seed.value),Number(step.value))};
$('play').onclick=()=>{playing=!playing;if(!playing)following=false;controls()};
$('follow').onclick=()=>{following=complete||!following;if(following){playing=true;latest(true)}controls()};
seek.oninput=()=>{if(current){playing=false;following=false;elapsed=Number(seek.value)/25;draw();controls()}};
for(const id of ['rates','mode'])$(id).onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 for(const x of $(id).children)x.setAttribute('aria-pressed',String(x===b));
 if(id==='rates')speed=Number(b.dataset.v);else{mode=b.dataset.v;frame=-1;draw()}
};
const valid=n=>Number.isSafeInteger(n)&&n>=0;
async function poll(){
 let repeat=!bundle;
 try{
  const m=bundle||await get('manifest.json');
  const next=m.pairs.filter(p=>valid(p?.seed)&&Array.isArray(p.steps)).map(p=>({seed:p.seed,steps:[...new Set(p.steps.filter(valid))].sort((a,b)=>a-b)})).filter(p=>p.steps.length);
  complete=!!bundle||m.status==='done';
  if(m.status==='failed')status('Interrupted','alert');
  else if(bundle)status('Offline replay');
  else if(complete)status('Complete');
  else status(next.length?'Live updates':'Waiting',next.length?'active':'');
  if(next.length){
   pairs=next;
   if(following||!current)await latest(false);
   else if(!loading)choices(current.s,current.t);
   if(complete&&current&&!loading&&!$('warning').textContent)repeat=false;
  } else if(complete){warning('No matching evaluation clips.');repeat=false}
  controls();
 }catch(e){
  status(current?'Cached replay':'Connecting','alert');
  if(!current)warning('Waiting for the clip index. '+e.message);
 }finally{if(repeat)setTimeout(poll,2500)}
}
new ResizeObserver(repaint).observe($('scenea'));
window.addEventListener('ab-ready',repaint);
repaint();controls();requestAnimationFrame(tick);poll();
