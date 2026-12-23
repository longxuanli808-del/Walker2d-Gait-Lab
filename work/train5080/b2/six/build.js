const fs=require('fs'),{createCanvas}=require('../export/node_modules/@napi-rs/canvas');
const c=createCanvas(1024,1024), g=c.getContext('2d'),s=0.0015;
const orange='#ff6106',navy='#13294b',peach='#ffc18c',tangerine='#e94d03',brown='#522309',ink='#37190e',cream='#fff1d7';
const fill=(color,x,y,w,h)=>{g.fillStyle=color;g.fillRect(x,y,w,h)};
const grad=(y1,y2,c1,c2)=>{let a=g.createLinearGradient(0,y1,0,y2);a.addColorStop(0,c1);a.addColorStop(1,c2);fill(a,0,y1,240,y2-y1)};
const rect=(x,y,w,h,col)=>fill(col,x,y,w,h);
const uv={};
function stamp(name,id,col,pattern){
 const x=id%4*256+8,y=Math.floor(id/4)*256+8;
 g.save();g.translate(x,y);
 fill(col,-8,-8,256,256);
 g.beginPath();g.rect(0,0,240,240);g.clip();
 if(pattern)pattern();
 g.restore();
 uv[name]=[x,y,x+240,y+240];
}
stamp('orange',0,orange);
stamp('face',1,orange,()=>{
 // Single flat sheet, all features drawn directly on the head.
 rect(23,46,194,176,peach);
 rect(45,23,172,44,brown);rect(23,46,139,47,brown);
 rect(23,86,15,29,brown);rect(38,86,24,19,brown);rect(62,86,24,7,brown);
 rect(86,86,52,19,brown);rect(138,86,24,7,brown);
 rect(194,60,23,45,brown);rect(178,62,17,19,brown);
 rect(162,66,16,28,peach);
 for(const x of [62,158]){rect(x,117,24,52,ink);rect(x+11,120,11,11,'#fffbea')}
 rect(23,169,27,23,'#ff8657');rect(190,169,27,23,'#ff8657');
 rect(97,181,11,21,ink);rect(132,181,11,21,ink);rect(105,192,29,10,ink);
 grad(196,222,'#b34d1300','#af430a12');
});
stamp('body',2,orange,()=>{
 for(let i=0;i<3;i++)rect(60-i*16,137+i*17,120+i*32,17,'#df4900');
 rect(28,180,184,35,'#df4900');grad(0,45,'#99220060','#99220000');
});
stamp('bodySide',3,orange,()=>grad(0,45,'#99220060','#99220000'));
stamp('arm',4,orange,()=>{rect(0,178,240,22,tangerine);rect(0,200,240,40,peach);grad(0,27,'#99220026','#99220000')});
stamp('palm',5,peach);
stamp('leg',6,navy,()=>{rect(0,188,240,39,cream);rect(0,227,240,13,'#ff7005');grad(0,29,'#08162d80','#08162d00')});
stamp('navy',7,navy);stamp('sole',8,'#f96200');
const parts=[];
function part(name,center,pivot,size,defaultUV,extra){
 const m=a=>a.map(n=>+(n*s).toFixed(7));
 parts.push({name,center:m(center),pivot:m(pivot),size:m(size),uv:Object.fromEntries(['front','right','left','back','top','bottom'].map(f=>[f,uv[extra[f]||defaultUV]]))});
}
part('Head',[0,749,0],[0,584,0],[330,330,330],'orange',{front:'face'});
part('Hoodie',[0,445,0],[0,306,0],[232,278,151],'bodySide',{front:'body',top:'orange',bottom:'orange'});
for(const i of [-1,1])part(i===-1?'Arm.R':'Arm.L',[i*163.4,431,0],[i*163.4,528,0],[94,296,131],'arm',{top:'orange',bottom:'palm'});
for(const i of [-1,1])part(i===-1?'Leg.R':'Leg.L',[i*61,153,0],[i*61,302,0],[110,306,129],'leg',{top:'navy',bottom:'sole'});
const fps=60,N=72;
function stance(angle){
 return s*(302*Math.cos(angle)+64.5*Math.abs(Math.sin(angle))-302)
}
const frames=Array.from({length:N+1},(_,k)=>{
 const phase=k/N*2*Math.PI, t=Math.cos(phase), sway=Math.sin(phase);
 const a=t*.52, b=-t*.52, arm=-.51*Math.cos(phase-.08);
 const walk=[0,0,arm,-arm,a,b];
 return {lift:+Math.max(stance(a),stance(b)).toFixed(7),angles:walk.map(v=>+v.toFixed(7))}
});
const rig={parts,motion:{fps,frames}};
fs.writeFileSync(__dirname+'/rig.json',JSON.stringify(rig));
fs.writeFileSync(__dirname+'/atlas.png',c.toBuffer('image/png'));

