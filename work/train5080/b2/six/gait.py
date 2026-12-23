"""Bundle the read-only Walker diagnostic using only recorded JSON."""
import json
from pathlib import Path
here=Path(__file__).resolve().parent
data=here.parent/'records/results/b2walk01'
clip=json.loads((data/'clip-2000000.json').read_text())
result=json.loads((data/'eval-2000000.json').read_text())
assert len(clip['frames'])==200 and clip['fps']==25 and len(result['episodes'])==20
page=r'''<!doctype html>
<html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>步态诊断 · Walker2d</title>
<style>
:root{--ink:#12294b;--dim:#52657f;--pale:#e1e8f1;--accent:#e35208;--left:#198b8a;--right:#3268c0}
*{box-sizing:border-box}
body{margin:0;background:#f3f6fa;color:var(--ink);font:14px/1.55 -apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1220px;margin:0 auto;padding:clamp(15px,3vw,35px)}
header,.row,.group{display:flex;align-items:center;gap:10px}
header,.row{justify-content:space-between}
header{margin:0 0 21px;gap:15px}
p,figure,h1,h2{margin:0}
h1{font-size:clamp(21px,2.3vw,29px);font-weight:780;line-height:1.3}
h2{font-size:16px}
p,.note{font-size:13px;color:var(--dim)}
.key{font-weight:600;font-size:12px;color:#4e637d;letter-spacing:1px}
.badge{padding:6px 12px;white-space:nowrap;font-weight:680;background:#e4ebf5;border-radius:20px;font-size:12px}
.grid{display:grid;grid-template-columns:minmax(0,1.85fr) minmax(318px,1fr);gap:17px}
.panel{background:white;overflow:hidden;border-radius:18px;border:1px solid var(--pale);box-shadow:0 5px 18px #13294b04}
.pad{padding:16px 21px}
.player{display:flex;flex-direction:column}
#field{display:block;width:100%;height:auto;aspect-ratio:2.15;background:#f4f9ff}
.dot::before{content:"";display:inline-block;background:var(--dot);width:9px;height:9px;border-radius:50%;margin-right:6px}
button{background:#edf2f8;border:0;border-radius:9px;color:var(--ink);font:inherit;font-size:13px;font-weight:650;cursor:pointer;min-height:33px;padding:5px 10px;white-space:nowrap}
button:focus-visible,#seek:focus-visible{outline:3px solid #3172c3;outline-offset:2px}
button:hover{background:#dee9f6}
button:active{transform:translateY(1px)}
button.selected,#play{background:var(--ink);color:white}
#play{display:inline-flex;align-items:center;justify-content:center;gap:7px;min-width:75px}
#play svg{width:13px;height:13px;fill:currentColor}
#time{white-space:nowrap;font-size:13px;font-weight:660}
#controls{flex-wrap:wrap;gap:8px;margin:12px 0 0}
#controls .group{gap:5px}
#controls #rates{gap:1px;background:#edf2f8;border-radius:9px}
#rates button{background:transparent;font-weight:600}
#rates button.selected{color:white;background:var(--ink)}
#plot{position:relative;height:104px;margin-top:11px;touch-action:none}
#chart,#seek{position:absolute;inset:0;width:100%;height:100%;margin:0}
#seek{cursor:col-resize;opacity:0}
#plot:focus-within{outline:2px solid #82abdd;outline-offset:1px;border-radius:3px}
#axis{font-size:11px;color:var(--dim);margin-top:1px}
.timing{display:flex;flex-direction:column;justify-content:space-evenly;flex:1}
.cut{border-top:1px solid var(--pale)}
aside{display:flex;flex-direction:column}
aside section{padding:17px 22px;flex:1;display:flex;flex-direction:column;justify-content:center;gap:9px}
aside section+section{border-top:1px solid var(--pale)}
aside section:first-child{background:linear-gradient(125deg,#fcfdff,#f3f8ff);flex:0;padding-block:14px;gap:3px}
strong{font-size:28px;letter-spacing:-.6px;line-height:1.35}
strong small{font-size:15px;font-weight:570;letter-spacing:0}
.hero{font-size:36px;color:var(--accent);font-weight:750}
.bar{height:8px;background:#eef2f8;overflow:hidden;border-radius:20px}
.bar>span{display:block;height:100%;background:var(--dot);border-radius:20px}
#tiles{display:grid;grid-template-columns:repeat(20,1fr);gap:3px}
#tiles span{height:20px;border-radius:3px;background:#d9e1ec}
#tiles span.ok{background:#1b826f}
footer{margin-top:17px;display:grid;grid-template-columns:1fr 1fr;gap:22px}
footer p{font-size:12px}
@media(max-width:910px){
 .grid{grid-template-columns:1fr}main{max-width:785px}
 aside{display:grid;grid-template-columns:1fr 1fr}
 aside section:first-child{grid-column:1/-1}aside section{justify-content:flex-start}
 aside section:last-child{grid-column:1/-1}
}
@media(max-width:580px){
 main{padding:12px 10px 22px}.pad,aside section{padding:13px}
 header{margin:5px 2px 15px}.key{font-size:10px}.badge{font-size:10px;padding:5px 7px}
 .pad.row{align-items:flex-start;flex-direction:column;gap:4px}
 #controls button{font-size:12px;padding:5px 8px}
 #time{order:-1;width:100%}
 #controls #rates{gap:0}
 .note,p{font-size:12px}aside,footer{display:block}
 #controls #prev,#controls #next{padding:4px 7px}
 #play{min-width:55px}footer p{margin-bottom:7px}
}
</style>
<main>
<header>
<div class="group"><svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="12" fill="#13294b"/><path d="M13 6v25" stroke="#b6d8fc" stroke-dasharray="3 3" stroke-width="2"/><path d="M13 27L27 11" stroke="#ff732a" stroke-width="5" stroke-linecap="round"/><circle cx="13" cy="27" r="3.4" fill="white"/></svg>
<div><div class="key">Walker2d-v5　/　PPO</div><h1>步态诊断</h1></div></div>
<span class="badge">200 万步 · 离线回放</span>
</header>
<div class="grid">
<figure class="panel player">
<div class="pad row"><h2>原始骨架　<span class="note" id="ep"></span></h2>
<div class="group note"><span class="dot" style="--dot:var(--accent)">躯干</span><span class="dot" style="--dot:var(--right)">右腿</span><span class="dot" style="--dot:var(--left)">左腿</span></div></div>
<canvas id="field" width="1500" height="698" aria-label="以髋关节为中心的侧视骨架和躯干相对垂线的夹角"></canvas>
<div class="pad timing">
<div class="row"><h2>躯干倾角</h2><div class="note">正值前倾，负值后仰</div></div>
<div id="plot"><canvas id="chart"></canvas><input aria-label="拖动查看各帧，左右方向键可逐帧操作" id="seek" type="range" min="0" max="199" value="33"></div>
<div class="row" id="axis"><span>0 秒</span><span>拖动曲线逐帧查看</span><span>8 秒</span></div>
<div id="controls" class="row">
<div class="group"><button id="play"><svg viewBox="0 0 15 15"><path id="symbol" d="M2 1L14 7.5 2 14Z"/></svg><span id="txt">播放</span></button>
<button id="prev" title="上一帧（←）">上一帧</button><button id="next" title="下一帧（→）">下一帧</button></div>
<span id="time"></span>
<div class="group" id="rates"><button data-r=".25">0.25×</button><button data-r=".5" class="selected">0.5×</button><button data-r="1">1×</button></div>
</div>
</div>
<div class="pad cut"><p id="caption"></p></div>
</figure>
<aside class="panel">
<section><h2>20 回合独立评估</h2><p id="meta"></p></section>
<section>
<div class="row"><b>双脚均未触地</b><strong id="flight" class="hero"></strong></div>
<div class="bar" style="--dot:#f76213"><span id="flightbar"></span></div>
<p id="air"></p>
</section>
<section>
<b>左右脚触地比例</b>
<div class="row"><span class="dot" style="--dot:var(--right)">右脚</span><b id="right"></b></div>
<div class="bar" style="--dot:var(--right)"><span id="rightbar"></span></div>
<div class="row"><span class="dot" style="--dot:var(--left)">左脚</span><b id="left"></b></div>
<div class="bar" style="--dot:var(--left)"><span id="leftbar"></span></div>
<p>右脚触地时间约为左脚的两倍。双脚同时触地时，两侧各计一次。</p>
</section>
<section>
<div class="row"><b>坚持满 8 秒</b><strong id="finish"></strong></div>
<div id="tiles"></div>
<div class="row note"><span class="dot" style="--dot:#1b826f" id="done"></span><span class="dot" style="--dot:#c4cfdf" id="stop"></span></div>
</section>
<section><div class="row"><b>回合平均速度</b><strong id="speed"></strong></div>
<p>频繁腾空、支撑不均且多次提前结束，尚未形成稳定的步行。</p></section>
</aside>
</div>
<footer>
<p id="source"></p>
<p>触地数据来自另 20 个回合的仿真接触记录，以全部环境步为分母。回放只记录关节位置，不标注单帧触地状态。</p>
</footer>
</main>
<script>
'use strict';
const clip=CLIP_DATA,ev=EVAL_DATA;
const $=id=>document.getElementById(id),txt=(id,s)=>$(id).textContent=s;
const F=clip.frames, R=ev.episodes, N=F.length, fps=clip.fps;
const sum=k=>R.reduce((n,r)=>n+r[k],0),total=sum('steps');
const fmt=n=>n.toLocaleString('en-US'), pct=x=>(x*100).toFixed(1)+'%';
const A=F.map(p=>Math.atan2(p.shoulder[0]-p.hip[0],p.shoulder[1]-p.hip[1])*180/Math.PI);
const split=F.findIndex(p=>p.episode!==F[0].episode);
txt('meta','种子 '+R[0].seed+'–'+R.at(-1).seed+'　·　共 '+fmt(total)+' 步');
for(let k of ['flight','right','left']){const v=pct(sum(k)/total);txt(k,v);$(k+'bar').style.width=v}
txt('air','有 '+fmt(sum('flight'))+' 步双脚都未接触地面，能解释画面中的跳跃感。');
let done=ev.healthy_at_limit;
$('finish').innerHTML=done+' <small>/ '+R.length+' 回合</small>';
txt('done','完整 '+done+' 回合');txt('stop','提前结束 '+(R.length-done)+' 回合');
for(const e of R){
 const t=document.createElement('span');if(e.timeout&&!e.terminated)t.className='ok';
 t.title='种子 '+e.seed+' ｜ '+e.seconds+' 秒 ｜ 腾空 '+pct(e.flight/e.steps);$('tiles').appendChild(t)
}
$('speed').innerHTML=ev.means.speed.toFixed(2)+' <small>m/s</small>';
txt('caption','这段回放中，'+N+' 帧里有 '+A.filter(a=>a>20).length+' 帧前倾超过 20°，最大前倾 '+Math.max(...A).toFixed(1)+'°。'+(split/fps).toFixed(2)+' 秒处切换回合。');
txt('source','示例片段从种子 '+clip.seed+' 开始，以每秒 '+fps+' 帧记录两个回合。角度由髋部至躯干顶端的连线相对竖直方向计算，20° 仅作观察参考。');
const field=$('field'), chart=$('chart'), seek=$('seek');
const c=field.getContext('2d'), g=chart.getContext('2d');
const ink='#13294b',dim='#546a85',orange='#e55408',blue='#3268c0',teal='#198b8a';
const path=(c,a,color,w=1,dash=[])=>{c.setLineDash(dash);c.beginPath();a.forEach(p=>c.lineTo(...p));c.strokeStyle=color;c.lineWidth=w;c.stroke();c.setLineDash([])};
const dot=(c,p,r,col)=>{c.beginPath();c.arc(...p,r,0,2*Math.PI);c.fillStyle=col;c.fill()};
function label(c,s,x,y,sz,col=dim,align='left',weight=500){
 c.font=weight+' '+sz+'px Arial,"PingFang SC","Microsoft YaHei","Heiti TC",sans-serif';
 c.fillStyle=col;c.textAlign=align;c.fillText(s,x,y)
}
function skeleton(i){
 const f=F[i],a=A[i],v=a*Math.PI/180;
 const S=156,O=368,Y=310;
 c.setTransform(2,0,0,2,0,0);c.clearRect(0,0,750,349);
 const p=([x,z])=>[O+(x-f.hip[0])*S,Y-z*S],H=p(f.hip),T=p(f.shoulder);
 const bg=c.createLinearGradient(0,0,0,340);bg.addColorStop(0,'#eaf2fb');bg.addColorStop(1,'#fbfdff');
 c.fillStyle=bg;c.fillRect(0,0,750,349);
 for(let y=Y;y>0;y-=S/4)path(c,[[0,y],[750,y]],'#dfe9f4');
 const shift=O-f.hip[0]*S;
 for(let k=Math.ceil(-4*shift/S);k<4*(750-shift)/S;k++){
   const x=shift+k*S/4;path(c,[[x,0],[x,Y]],'#dde8f4');
   path(c,[[x,Y],[x,Y+(k%4===0?10:5)]],'#8da2bc',1.5);
   if(k%4===0) label(c,k/4+' m',x,338,13,dim,'center')
 }
 path(c,[[0,Y],[750,Y]],'#6a829e',2);
 label(c,'当前'+(a>=0?'前倾':'后仰'),23,35,16,dim,'left',600);
 label(c,Math.abs(a).toFixed(1)+'°',21,80,42,ink,'left',700);
 label(c,'前进方向 →',725,36,16,dim,'right',600);
 path(c,[[O,17],[O,Y]],'#667c98',1.7,[6,5]);
 label(c,'竖直',O-9,24,13,dim,'right');
 c.lineCap='round';c.lineJoin='round';
 for(const j of [1,0]){
  const [k,l,h,t]=f.legs[j].map(p), col=j?teal:blue;
  path(c,[H,k,l,h,t],'#ffffffd9',13);
  path(c,[H,k,l,h,t],col,9);path(c,[h,t],col,13);
  for(const q of [k,l]){dot(c,q,7,col);dot(c,q,3.3,'white')}
 }
 const theta=-Math.PI/2;
 c.beginPath();c.moveTo(...H);c.arc(...H,82,theta,theta+v,v<0);
 c.closePath();c.fillStyle='#ff6c1829';c.fill();
 c.beginPath();c.arc(...H,81,theta,theta+v,v<0);c.strokeStyle=orange;c.lineWidth=2.5;c.stroke();
 path(c,[H,[O+92*Math.sin(v),H[1]-92*Math.cos(v)]],orange,1.7,[4,4]);
 path(c,[H,T],orange,13);dot(c,T,6.5,orange);dot(c,T,3,'white');
 dot(c,H,9,ink);dot(c,H,4,'white');
 const side=v<0?-1:1, xx=O+side*159, yy=H[1]-56;
 path(c,[[O+41*Math.sin(v),H[1]-41*Math.cos(v)],[xx-side*41,yy],[xx,yy]],'#9f4c26',1.1);
 label(c,'躯干',xx+side*9,yy+5,16,'#a33d04',v<0?'right':'left',600);
}
function curve(i){
 const w=chart.clientWidth,h=chart.clientHeight,k=Math.min(2,window.devicePixelRatio||1);
 if(!w)return;chart.width=w*k;chart.height=h*k;g.scale(k,k);
 const x=j=>w*j/(N-1),y=a=>h*.5-a*h/120;
 g.fillStyle='#fff2e8';g.fillRect(0,0,w,y(20));
 path(g,[[0,y(20)],[w,y(20)]],'#faaa7c',1,[4,4]);
 path(g,[[0,y(0)],[w,y(0)]],'#9fb0c7',1);
 for(const [u,v] of [[0,split],[split,N]]){
  const pts=A.slice(u,v).map((a,j)=>[x(j+u),y(a)]);
  path(g,pts,blue,2);g.save();g.beginPath();g.rect(0,0,w,y(20));g.clip();path(g,pts,orange,2.4);g.restore()
 }
 const r=x(split)-w/(N-1)*.5;
 path(g,[[r,0],[r,h]],'#8096af',1.1,[4,4]);
 label(g,'重置',r-4,h-3,11,dim,'right');label(g,'20°',w-2,13,11,'#974005','right');
 path(g,[[x(i),0],[x(i),h]],ink,1.2);
 dot(g,[x(i),y(A[i])],6,ink);dot(g,[x(i),y(A[i])],3,'white')
}
let frame=33,play=false,rate=.5,last=0,clock=frame/fps;
function show(i){
 frame=i;seek.value=i;skeleton(i);curve(i);
 txt('ep','第 '+F[i].episode+' 回合　·　第 '+(i+1)+' 帧');
 txt('time',(i/fps).toFixed(2)+' / '+(N/fps).toFixed(2)+' 秒')
}
function toggle(v){
 play=v;last=0;txt('txt',play?'暂停':'播放');
 $('symbol').setAttribute('d',play?'M2 1h4v13H2zM9 1h4v13H9z':'M2 1L14 7.5 2 14Z')
}
function jump(i){toggle(false);i=Math.max(0,Math.min(N-1,i));clock=i/fps;show(i)}
$('play').onclick=()=>toggle(!play);
$('prev').onclick=()=>jump(frame-1);$('next').onclick=()=>jump(frame+1);
seek.oninput=()=>jump(+seek.value);
for(const b of $('rates').children)b.onclick=()=>{
 rate=+b.dataset.r;for(const a of $('rates').children)a.classList.toggle('selected',a===b)
};
window.addEventListener('keydown',e=>{
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();jump(frame+(e.key==='ArrowLeft'?-1:1))}
 if(e.key===' '&&e.target.tagName!=='BUTTON'){e.preventDefault();toggle(!play)}
});
function animate(t){
 if(play){
  if(last)clock=(clock+Math.min(120,t-last)*.001*rate)%(N/fps);
  last=t;const i=Math.floor(clock*fps);if(frame!==i)show(i)
 }
 requestAnimationFrame(animate)
}
show(frame);requestAnimationFrame(animate);addEventListener('resize',()=>curve(frame))
</script></html>'''
def encode(x):
 return json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
(here/'gait.html').write_text(page.replace('CLIP_DATA',encode(clip)).replace('EVAL_DATA',encode(result)),encoding='utf-8')
