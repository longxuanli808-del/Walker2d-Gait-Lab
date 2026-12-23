/* B2, block silhouette. All lengths on the ruler and all joints are measured in
 * simulated metres. Only the counter-swing and hood yaw are decorative. */
(function(){
'use strict';
const lim=(x,l,h)=>Math.min(h,Math.max(l,x));
const plus=([x,y],[u,v],k=1)=>[x+u*k,y+v*k];
const unit=([x,y],[u,v])=>{const d=Math.hypot(u-x,v-y)||1;return [(u-x)/d,(v-y)/d]};
const side=([x,y])=>[y,-x];
window.drawAB=function(c,W,H,p,mode='b2'){
 if(!p)return;
 c.save();
 const k=H/540,w=W/k,cam=Number.isFinite(p.camera)?p.camera:p.hip[0];
 const s=126,h=445,left=.44*w-cam*s;
 c.scale(k,k);
 function ramp(x,y,X,Y,...cols){
  const a=c.createLinearGradient(x,y,X,Y);cols.forEach((v,i)=>a.addColorStop(i/(cols.length-1),v));return a
 }
 function rect(x,y,u,v,col){c.fillStyle=col;c.fillRect(x,y,u,v)}
 function poly(q,col){
  c.beginPath();c.moveTo(...q[0]);for(let i=1;i<q.length;i++)c.lineTo(...q[i]);c.closePath();c.fillStyle=col;c.fill()
 }
 rect(0,0,w,540,ramp(0,0,0,h,'#dae6f2','#eff5fb','#f4f8fc'));
 rect(0,h,w,540-h,ramp(0,h,0,540,'#c5d5e6','#e0eaf5'));
 const start=Math.floor(-left/s)-1;
 for(let i=start;i<=start+Math.ceil(w/s)+3;i++){
  let x=left+i*s;
  for(let j=0;j<4;j++){
   rect(x+j*s/4,0,j===0?1.1:.8,h,j===0?'#89a8c744':'#9bb5d02f');
   rect(x+j*s/4,h,j===0?2:1,j===0?14:7,j===0?'#526f91':'#839eba')
  }
  c.font='600 17px Arial, sans-serif';c.fillStyle='#395a7d';c.textBaseline='middle';c.textAlign='center';c.fillText(i+' m',x,h+33)
 }
 for(let j=1;j*s/4<h;j++)rect(0,h-j*s/4,w,j%4===0?1.1:.8,j%4===0?'#89a8c744':'#9bb5d02f');
 rect(0,h,w,2,'#6a86a6');
 c.translate(left,h);c.scale(s,s);
 function shadow(x,r,q){
  c.save();c.translate(x,0);c.scale(r,.062);
  const g=c.createRadialGradient(0,0,0,0,0,1);g.addColorStop(0,'rgba(20,48,88,'+q+')');g.addColorStop(1,'rgba(20,48,88,0)');
  rect(-1,-1,2,2,g);c.restore()
 }
 const pt=([x,z])=>[x,-z],hip=pt(p.hip),sh=pt(p.shoulder),legs=p.legs.map(l=>l.map(pt));
 const angle=Math.atan2(sh[0]-hip[0],hip[1]-sh[1]);
 shadow(hip[0]+.06,.83,.10);
 for(const [,,heel,toe] of legs){
  shadow((heel[0]+toe[0])/2,.39,.26*Math.exp(6*Math.min(0,Math.max(heel[1],toe[1])+.06)));
 }
 // The front panel uses the approved 240-unit pixel painting, unfiltered.
 function panel(x,y,a,b,col){rect(x,y,a,b,col)}
 function face(){
  const skin=ramp(30,42,205,233,'#ffd098','#ffc18c','#ecae79');
  const hair=ramp(32,23,130,118,'#602b0f','#4e210b'),ink='#341a10';
  panel(23,46,194,176,skin);
  poly([[23,46],[45,46],[45,23],[217,23],[217,105],[194,105],[194,81],[178,81],[178,66],[162,66],[162,94],[138,94],[138,105],[86,105],[86,93],[62,93],[62,105],[38,105],[38,115],[23,115]],hair);
  for(const x of [62,158]){
   panel(x,117,24,52,ink);panel(x+11,120,11,11,'#fffbed');
  }
  panel(23,169,27,23,'#fa8658');panel(190,169,27,23,'#fa8658');
  poly([[97,181],[108,181],[108,192],[132,192],[132,181],[143,181],[143,202],[97,202]],ink)
 }
 function hoodie(){
  poly([[28,215],[28,171],[44,171],[44,154],[60,154],[60,137],[180,137],[180,154],[196,154],[196,171],[212,171],[212,215]],'#d94802');
  rect(0,0,240,58,ramp(0,0,0,58,'#92270059','#9e280000'));
 }
 function section(x,y,dx,dy,d,front,pattern){
  c.save();c.transform(dx/240,dy/240,0,d/240,x,y);rect(-.5,-.5,241,241,front);
  if(pattern)pattern();
  rect(0,0,240,240,ramp(0,0,80,240,'#ffeec71f','#ffd09c00','#61230510'));
  c.restore()
 }
 // A near-side axonometric projection, rotated around the measured hip.
 function block(y,depth,span,height,top,sideCol,frontCol,frontPattern,sidePattern){
  const x=-(depth+span)/2,dx=x+depth,v=-span*.135,u=-depth*.133;
  section(x,y,depth,-u,height,sideCol,sidePattern);
  section(dx,y-u,span,v,height,frontCol,frontPattern);
  poly([[x,y],[dx,y-u],[dx+span,y-u+v],[x+span,y+v]],top)
 }
 function torso(){
   block(-.885,.408,.403,.87,ramp(0,-.85,0,-.76,'#ff8c35','#fd5b05'),'#cd4600','#ff6005',hoodie)
 }
 function head(){
   c.save();c.translate(.012,-.005);
   block(-1.85,.815,.7,1.03,ramp(0,-1.941,.26,-1.732,'#ff973d','#ff6206'),'#ce4b06','#ff6004',face);
   c.restore();
 }
 const stride=legs.map(([a,b])=>Math.atan2(a[0]+b[0]-2*hip[0],a[1]+b[1]-2*hip[1]));
 const swing=lim(.6*(stride[0]-stride[1]),-.92,.92);
 function arm(back){
  c.save();c.translate(back?.278:-.235,-.682);c.rotate(back?-swing:swing);
  function front(){rect(0,178,240,22,back?'#c53d00':'#e74b02');rect(0,200,240,40,back?'#e3a876':'#ffc18c')}
  function edge(){rect(0,178,240,22,back?'#ad3300':'#ba3c02');rect(0,200,240,40,back?'#bf855a':'#dc9e6c')}
  block(-.163,.265,.145,.91,'#ff7721',back?'#ae3900':'#d44b04',back?'#da4b02':'#ff6206',front,edge);
  c.restore()
 }
 function legs3(i){
  const [knee,ankle,heel,toe]=legs[i],back=i===1;
  const high=unit(hip,knee),low=unit(knee,ankle),sole=unit(heel,toe);
  const side1=side(high),side2=side(low),avg=unit([0,0],plus(side1,side2));
  const taper=Math.max(.61,avg[0]*side1[0]+avg[1]*side1[1]);
  // Use the same world-space joint line on each leg. The visible near and
  // far faces extend to opposite sides of it, like the two jacket sleeves.
  const dark=back?'#0f203a':'#13294b',lit=back?'#172e52':'#23426e';
  const rear=back?-.085:-.204,front=back?.278:.159;
  const upper=plus(hip,high,-.09);
  const aa=plus(upper,side1,rear),bb=plus(upper,side1,front);
  const cc=plus(knee,avg,front/taper),dd=plus(knee,avg,rear/taper);
  // Match the lowest point of the foot capsule. A square boot rotated by
  // angle A would otherwise sink up to 2.5 cm into the ground.
  const foot=[heel[0],heel[1]-.06*(Math.abs(sole[1])+Math.abs(sole[0])-1)];
  const topLeft=plus(plus(foot,sole,-.06),side(sole),.136);
  const topRight=plus(plus(foot,sole,.26),side(sole),.136);
  const ee=plus(plus(ankle,low,-.19),side2,.223),ff=plus(plus(ankle,low,-.19),side2,-.104);
  const seam=(p,q)=>plus(p,unit(p,q),.64*Math.hypot(q[0]-p[0],q[1]-p[1]));
  const f=seam(aa,bb),g=seam(dd,cc),l=seam(ff,ee);
  const darkRamp=ramp(...aa,...ff,'#08162f',dark,dark);
  const lock=seam(topLeft,topRight);
  poly([aa,bb,cc,ee,ff,dd],darkRamp);
  poly([f,bb,cc,ee,l,g],lit);
  poly([ff,ee,topRight,topLeft],dark);
  poly([l,ee,topRight,lock],lit);
  c.save();c.translate(...foot);c.rotate(Math.atan2(sole[1],sole[0]));
  rect(-.06,-.145,.32,.163,back?'#bfad91':'#e0ceb1');
  rect(.135,-.145,.125,.163,back?'#eadcc4':'#fff1d7');
  rect(-.06,.013,.32,.047,back?'#bf4903':'#da5601');rect(.135,.013,.125,.047,back?'#e95d00':'#ff7709');
  c.restore()
 }
 function bone(points,width,color){
   c.lineJoin='round';c.lineCap='round';c.strokeStyle=color;c.lineWidth=width;
   c.beginPath();c.moveTo(...points[0]);for(let j=1;j<points.length;j++)c.lineTo(...points[j]);c.stroke()
 }
 function raw(){
  for(const i of [1,0]){
   const [k,a,heel,toe]=legs[i],color=i?'#3564a6':'#f66a18';
   bone([hip,k,a],.079,color);bone([heel,toe],.12,color);
   for(const v of [k,a])bone([v,v],.036,'#fff')
  }
  bone([hip,sh],.10,'#102844');for(const v of [hip,sh])bone([v,v],.046,'#fff')
 }
 function aligned(fn){
  c.save();c.translate(...hip);c.rotate(angle);fn();c.restore()
 }
 if(mode==='raw')raw();
 else {
  aligned(()=>arm(true));legs3(1);legs3(0);
  aligned(()=>{torso();arm(false);head()})
 }
 if(p.contact){
  for(const i of [1,0])if(p.contact[i]){
    const [,,a,b]=legs[i],m=Math.abs(a[1]-b[1])<.02?(a[0]+b[0])*.5:a[1]>b[1]?a[0]:b[0];
    bone([[m-.125,.027],[m+.125,.027]],.035,'#098b82');
  }
 }
 c.restore()
};
})();
