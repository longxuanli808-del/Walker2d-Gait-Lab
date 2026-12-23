'use strict';
/**
 * Render the same recorded motion twice per panel using the project's paired
 * character and joint renderer. Raw RGBA leaves the process on stdout.
 */
const fs = require('node:fs');
const path = require('node:path');
const {createCanvas, loadImage} = require('../../b2/export/node_modules/@napi-rs/canvas');
const [a, b, run, snapshot, index] = process.argv.slice(2);
if (!['p4e11','p4e12'].includes(run)) throw Error('Unexpected study');
const qa = run === 'p4e11';
const clips = [a, b].map(f => JSON.parse(fs.readFileSync(f, 'utf8')));
const source = clips[0].steps === (qa?10000000:18000000) && clips[0].frames.every((f,i) =>
    JSON.stringify(f) === JSON.stringify(clips[1].frames[i]));
global.window = {};
require('../../p4e11/view/art.js');
const width=1920, height=1080;
const c = createCanvas(width,height);
const ctx = c.getContext('2d');
const navy='#13294b', muted='#4a6381', left='#1a66ae', right='#a64507', green='#097757';
const contactColors = ['#f78638','#55a6f2'];
const panelW = 915, sceneH = 610, panelY = 114, sceneY = 194;
const k = clips[0].steps / 1000000;
const fps = clips[0].fps, nFrames = clips[0].frames.length;

function box(x,y,w,h,r,fill,edge=null){
    ctx.beginPath();
    if (r) ctx.roundRect(x,y,w,h,r); else ctx.rect(x,y,w,h);
    if (fill) { ctx.fillStyle=fill; ctx.fill(); }
    if (edge) { ctx.strokeStyle=edge;ctx.lineWidth=1.5;ctx.stroke(); }
}
function text(str,x,y,px,weight=500,color=navy,align='left',family='Helvetica Neue'){
    ctx.font=weight+' '+px+'px "'+family+'", Arial, sans-serif';
    ctx.fillStyle=color;ctx.textAlign=align;ctx.textBaseline='middle';
    ctx.fillText(str,x,y);
}
function timeLabel(sec){return sec.toFixed(2)+' s';}
function header(frame){
    box(0,0,width,height,0,'#f1f5fa');
    box(34,26,8,57,3,'#ff5f05');
    text("Walker2d",62,54,43,700);
    text('Heel lowering and walking stability',305,56,33,500,muted);
    text(qa?'Phase 4E.11':'Phase 4E.12',1170,55,24,600,muted,'right');
    box(1194,38,2,34,0,'#c5d3e3');
    text('Checkpoint  +'+k.toFixed(Number.isInteger(k)?0:2)+'M',1224,54,29,700);
    text(timeLabel(frame/fps)+'  /  8.00 s',1885,54,28,600,navy,'right','Menlo');
}
function stat(label,value,x,color=navy){
    text(label,x,837,21,500,muted,'center');
    text(value,x,879,31,700,color,'center');
}
function bars(clip,frame,x){
    const start=x+55, end=x+panelW-25, w=(end-start)/nFrames;
    for (const [leg,y] of [[1,923],[0,949]]){
        text(leg?'L':'R',x+30,y+10,20,600,leg?left:right,'center');
        box(start,y,end-start,19,0,'#e8eff7');
        let first=-1;
        for (let i=0;i<=nFrames;i++) {
            if (i<nFrames && clip.frames[i].contact[leg]){
                if (first<0) first=i;
            } else if (first>=0){
                box(start+first*w,y,(i-first)*w,19,0,contactColors[leg]);
                first=-1;
            }
        }
    }
    for (let i=1;i<nFrames;i++) {
        if (clip.frames[i].episode !== clip.frames[i-1].episode){
            const x0 = start+i*w;
            box(x0-1,923,2,45,0,'#43546a');
        }
    }
    const marker=start+(frame+.5)*w;
    box(marker-5,915,10,62,4,'#ffffffed');
    box(marker-2.5,915,5,62,2,navy);
}
function panel(clip,frame,x,arm){
    const pose=clip.frames[frame];
    const color=arm?'#c44903':'#1a60a8';
    box(x,panelY,panelW,880,17,'#fff','#d2dde9');
    box(x+22,131,66,46,9,arm?'#fff0e6':'#e4f0ff');
    text(arm?(qa?'V3':'V4'):'H',x+55,154,29,700,color,'center');
    const intervention=qa?'Staged heel reward':'Stability and joint reward';
    const initial=qa?'Shared H starting policy':'Shared V3 starting policy';
    text(source?initial:(arm?intervention:'Original heel reward'),x+108,154,30,700);
    text('Episode '+pose.episode,x+panelW-26,154,23,500,muted,'right');
    ctx.save();
    ctx.translate(x,sceneY);ctx.beginPath();ctx.rect(0,0,panelW,sceneH);ctx.clip();
    window.drawAB(ctx,panelW,sceneH,pose,'both');
    ctx.restore();
    const clearance = leg => Math.max(0,(pose.legs[leg][2][1]-.06)*100).toFixed(1)+' cm';
    const state = (pose.contact[0]?1:0)+(pose.contact[1]?2:0);
    stat('Velocity',pose.speed.toFixed(2)+' m/s',x+114);
    stat('Left heel gap',clearance(1),x+339);
    stat('Right heel gap',clearance(0),x+564);
    stat('Foot contact',['None','Right','Left','Both'][state],x+789,state?green:muted);
    for(const d of [226,451,676]) box(x+d,826,1.5,67,0,'#e1e8f1');
    bars(clip,frame,x);
}
function footer(){
    let x=35;
    for (const [name,color,advance] of [['Left leg',contactColors[1],156],['Right leg',contactColors[0],173],['Foot contact','#16bd8e',210]]){
        box(x,1031,29,7,3.5,color);
        text(name,x+42,1034,22,600,muted);
        x+=advance;
    }
    text('Heel gap is measured in every pose, including swing.',954,1034,21,400,muted,'center');
    text('25 fps    ·    Independent episode resets',1886,1034,22,500,muted,'right');
}
async function main(){
    window.abBack = await loadImage(Buffer.from(window.abSky.split(',')[1],'base64'));
    if (window.abBack.width!==1536 || window.abBack.height!==540) throw new Error('Background asset unavailable');
    const frames = snapshot ? [+index] : Array.from({length:nFrames},(_,i)=>i);
    for (const frame of frames){
        header(frame);
        panel(clips[0],frame,33,0);
        panel(clips[1],frame,972,1);
        footer();
        if (snapshot) {
            fs.writeFileSync(snapshot,c.toBuffer('image/png'));
        } else {
            const buffer = c.data();
            for(let off=0;off<buffer.length;)off+=fs.writeSync(1,buffer,off,buffer.length-off);
        }
    }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
