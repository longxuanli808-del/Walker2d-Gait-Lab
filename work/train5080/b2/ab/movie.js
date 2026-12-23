// Offline paired checkpoint renderer. Motion is sampled directly, not interpolated.
'use strict';
const fs=require('node:fs'),path=require('node:path');
const {createCanvas,Path2D}=require('../export/node_modules/@napi-rs/canvas');
global.window={};global.Path2D=Path2D;
require('./art.js');
const [folder,stageList,preview,previewStage='0',previewFrame='0']=process.argv.slice(2);
const steps=JSON.parse(stageList);
const width=1600,height=900,pw=750,ph=540;
const canvas=createCanvas(width,height), c=canvas.getContext('2d');
const sprites=[createCanvas(pw,ph),createCanvas(pw,ph)];
const ink='#122947',muted='#526c89',orange='#f25a09',blue='#23579d',fog='#eff4fa';
const cols=[blue,orange];
const type='"Helvetica Neue", Arial, sans-serif';
const mono='"Menlo", monospace';
function rect(x,y,w,h,col,r=0){
 c.fillStyle=col;
 if(r){c.beginPath();c.roundRect(x,y,w,h,r);c.fill()}else{c.fillRect(x,y,w,h)}
}
function text(s,x,y,px,col=ink,weight=500,align='left',family=type){
 c.fillStyle=col;c.textAlign=align;c.font=weight+' '+px+'px '+family;c.textBaseline='middle';c.fillText(s,x,y);
}
function stepName(v){return v.toLocaleString('en-US')}
function header(i,j){
 rect(0,0,width,height,fog);
 c.save();c.transform(1,0,-.26,1,45,33);
 [orange,ink,blue].forEach((color,t)=>rect(t*15,0,10,31,color,2));c.restore();
 text('Gait comparison',101,48,31,ink,700);
 text('Walker2d-v5  /  PPO',374,50,20,muted,500);
 text('Steps per policy',779,49,21,muted,500,'right');
 text(stepName(steps[i]),802,48,33,ink,700);
 if(!steps[i])text('Untrained',840,49,21,muted,500);
 const ux=1177;
 const angle=j/200*2*Math.PI;
 c.lineWidth=4;
 c.beginPath();c.arc(ux,48,14,0,2*Math.PI);c.strokeStyle='#c6d6e6';c.stroke();
 if(j>0){c.beginPath();c.arc(ux,48,14,-Math.PI/2,angle-Math.PI/2);c.strokeStyle=blue;c.stroke()}
 text('Evaluation time',ux+31,49,21,muted);
 text((j/25).toFixed(2)+' / 8.00 s',1564,49,23,ink,600,'right',mono);
}
function timeline(i,j){
 const gap=10,bw=(width-72-gap*(steps.length-1))/steps.length;
 for(let n=0;n<steps.length;n++){
  const x=36+n*(bw+gap);
  rect(x,820,bw,7,n<i?'#748ea9':'#cfdeed',3);
  if(n===i)rect(x,820,Math.max(5,bw*(j+1)/200),7,orange,3);
  text(stepName(steps[n])+' steps',x+bw/2,856,19,n===i?'#b84100':muted,n===i?700:500,'center');
 }
}
function fmt(v){return (Math.abs(v)<.05?0:v).toFixed(1)}
function panel(n,seq,j){
 const f=seq.frames[j], x=n?814:36, y=97, color=cols[n];
 const tmp=sprites[n],ctx=tmp.getContext('2d');
 window.drawAB(ctx,pw,ph,f,'both');
 c.save();c.shadowColor='#13294b12';c.shadowOffsetY=3;c.shadowBlur=10;
 rect(x,y,pw,689,'#ffffff',20);c.restore();
 rect(x+20,y+16,42,40,color,10);text(n?'B':'A',x+41,y+36,25,'#ffffff',700,'center');
 text(n?'Gait-shaped reward':'Original reward',x+79,y+36,25,ink,600);
 if(n)text('Target 1.30 m/s',x+337,y+37,20,muted,500);
 const reset=seq.frames[Math.max(0,j-8)].episode!==f.episode;
 text((reset?'Reset  ·  ':'')+'Episode '+f.episode,x+pw-22,y+36,20,reset?'#b23d00':muted,600,'right');
 c.drawImage(tmp,x,y+72);
 const low=y+650;
 const speed=fmt(f.speed),tilt=fmt(f.tilt);
 text('Velocity',x+21,low,20,muted);
 text(speed+' m/s',x+223,low,23,ink,600,'right');
 rect(x+244,low-15,1.5,30,'#dce5ed');
 text('Trunk tilt',x+266,low,20,muted);
 text(tilt+'°',x+449,low,24,ink,600,'right');
 rect(x+470,low-15,1.5,30,'#dce5ed');
 text('Contact',x+489,low,20,muted);
 [0,1].forEach(t=>{
   const ok=f.contact[t],u=x+575+80*t;
   rect(u,low-18,74,36,ok?'#087b71':'#edf2f7',9);
   text(t?'Left':'Right',u+37,low,19,ok?'#ffffff':'#59728a',600,'center');
 });
}
(async()=>{
window.abBack=await require('../export/node_modules/@napi-rs/canvas').loadImage(window.abSky);
for(let i=0;i<steps.length;i++){
 if(preview&&i!==Number(previewStage))continue;
 const d=JSON.parse(fs.readFileSync(path.join(folder,'clip-'+steps[i]+'.json'),'utf8'));
 if(!preview)console.error('Rendering '+(i+1)+'/'+steps.length+' · '+stepName(steps[i])+' steps');
 for(let j=0;j<d.A.frames.length;j++){
  if(preview&&j!==Number(previewFrame))continue;
  header(i,j);panel(0,d.A,j);panel(1,d.B,j);timeline(i,j);
  if(preview){fs.writeFileSync(preview,canvas.toBuffer('image/png'));break}
  const frame=canvas.data();
  for(let k=0;k<frame.length;)k+=fs.writeSync(1,frame,k,frame.length-k);
 }
}

})().catch(e=>{console.error(e);process.exit(1)});
