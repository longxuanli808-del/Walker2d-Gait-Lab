// Render only local project art, sending RGBA frames on stdout.
'use strict';
const fs=require('node:fs'), path=require('node:path');
const {createCanvas,Path2D,GlobalFonts}=require('@napi-rs/canvas');
const [art,clipFile,preview]=process.argv.slice(2);
global.window={};global.Path2D=Path2D;
require(path.resolve(art));
const clip=JSON.parse(fs.readFileSync(clipFile,'utf8'));
const width=1280, height=720;
const canvas=createCanvas(width,height);
const c=canvas.getContext('2d');
const fonts=GlobalFonts.families.map(({family})=>family);
const han=['PingFang SC','Heiti SC','Arial Unicode MS','Hiragino Sans GB','Songti SC'].find(name=>fonts.includes(name));
const latin=fonts.includes('Arial')?'Arial':'sans-serif';
const font=(size,weight=500)=>{c.font=weight+' '+size+'px "'+latin+'", "'+(han||latin)+'", sans-serif'};
function label(x,y,w,h,r,color){
 c.fillStyle=color;c.beginPath();c.roundRect(x,y,w,h,r);c.fill();
}
function hud(frame){
 c.save();c.textBaseline='middle';c.textAlign='left';
 const left=30, top=25, h=48;
 const light='#fff4dc',white='#ffffff',bg='#102846f0',orange='#ff681a';
 const step=clip.steps.toLocaleString('en-US');
 const title=han? (clip.steps===0?'0 步 · 未训练':step+' 步'):(clip.steps===0?'STEP 0 · UNTRAINED':'STEP '+step);
 const episode=han?'第 '+frame.episode+' 回合':'EP '+frame.episode;
 font(22,600);const titleW=Math.ceil(c.measureText(title).width);
 label(left,top,titleW+100,h,15,bg);
 label(left+7,top+7,51,h-14,9,orange);
 c.fillStyle=white;font(20,700);c.fillText('B2',left+20,top+25);
 font(22,600);c.fillText(title,left+75,top+25);
 const speed=(Number(frame.speed)||0).toFixed(1)+' m/s';
 font(21,600);const ep=Math.ceil(c.measureText(episode).width);
 const rightW=ep+168;
 const right=width-rightW-30;
 label(right,top,rightW,h,15,bg);
 c.fillStyle=white;c.fillText(episode,right+20,top+25);
 label(right+ep+36,top+11,1,h-22,.4,'#ffffff55');
 c.fillStyle=light;c.fillText(speed,right+ep+54,top+25);
 c.restore();
}
for(const frame of clip.frames){
 window.drawB2(c,width,height,frame,'b2');hud(frame);
 if(preview){
  fs.writeFileSync(preview,canvas.toBuffer('image/png'));break;
 }
 const buf=canvas.data();
 for(let offset=0;offset<buf.length;){
   offset+=fs.writeSync(1,buf,offset,buf.length-offset);
 }
}
