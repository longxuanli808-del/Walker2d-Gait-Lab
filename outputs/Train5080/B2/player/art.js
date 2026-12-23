/* B2 — procedural vector puppet. Coordinate system is x forward, z up.
 * Pelvis, knees, ankles, heels and toes are measured from the simulator.
 * Head and arms are illustrative only. "raw" uses the actual torso length.
 */
(function(){
'use strict';
const PI=Math.PI, clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
const paths=new Map();
function path(d){if(!paths.has(d))paths.set(d,new Path2D(d));return paths.get(d)}
function toolkit(c){
  const fill=(d,col)=>{c.fillStyle=col;c.fill(path(d))};
  const stroke=(d,col,s)=>{c.strokeStyle=col;c.lineWidth=s;c.stroke(path(d))};
  const rect=(x,y,w,h,col)=>{c.fillStyle=col;c.fillRect(x,y,w,h)};
  const oval=(x,y,w,h,col)=>{c.fillStyle=col;c.beginPath();c.ellipse(x,y,w,h,0,0,2*PI);c.fill()};
  const round=(x,y,w,h,r,col)=>{c.fillStyle=col;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()};
  function grad(g,cols){cols.forEach((x,i)=>g.addColorStop(i/(cols.length-1),x));return g}
  const L=(x,y,X,Y,...cols)=>grad(c.createLinearGradient(x,y,X,Y),cols);
  const R=(x,y,r,...cols)=>grad(c.createRadialGradient(x,y,0,x,y,r),cols);
  return {fill,stroke,rect,oval,round,L,R}
}
function campus(c,w,x,t) {
  const {fill,stroke,rect,oval,round,L,R}=t;
  const H=540;
  rect(0,0,w,H,L(0,0,0,377,'#a4d8fb','#d7efff','#fff8e6'));
  function tile(period,offset,pad,fn){
    for(let u=(offset%period+period)%period-period;u<w+pad;u+=period){
      if(u< -pad)continue;
      c.save();c.translate(u,0);fn();c.restore()
    }
  }
  function cloud(cx,cy,s){
    c.save();c.translate(cx,cy);c.scale(s,s);
    fill('M-98 0 Q-91 -14 -70 -12 C-60 -37 -36 -34 -28 -26 C-23 -79 44 -66 46 -27 Q77 -34 87 -10 Q114 -8 117 0Z',L(0,-55,0,5,'#ffffffed','#ffffff59'));
    round(62,7,84,4,2,'#ffffff60');round(-120,-1,44,2,1,'#ffffff60');c.restore()
  }
  tile(1170,-x*2.7,1400,()=>{
    cloud(118,145,.91);cloud(428,190,.43);cloud(865,119,1.12);cloud(1095,220,.45);
    c.save();c.translate(245,90);stroke('M0 0 Q6 -3 11 3 Q15 -6 23 -6 M27 11 Q31 9 34 13 Q37 7 42 7','#75abc781',2.2);c.restore()
  });
  tile(560,-x*7,560,()=>{
    for(let j=0;j<12;j++){
      const ht=35+30*Math.cos(41*j)+34*Math.sin(16*j+12);
      round(j*47,285+ht,55,107,4,'#c5dfeb');
      round(j*47+6,276+ht,33,15,3,'#c5dfeb')
    }
  });
  rect(0,343,w,70,'#bcdcd6');
  function hall(s,y){
    c.save();c.translate(0,y);c.scale(s,s);
    rect(-166,-64,332,78,'#e9b398');
    fill('M-180 -62 L-145 -95 H145 L180 -62Z','#859eb1');
    fill('M-147 -92 H146 L152 -87 H-153Z','#9cb3c2');
    rect(-174,-64,348,6,'#fbefe0');
    rect(-166,-30,332,3,'#f7d5bc');
    for(let j=-6;j<=6;j++){
      const xx=j*25;
      round(xx-6,-52,12,21,2,'#fff0d4');
      rect(xx-4,-49,8,17,'#88a5b8');
      rect(xx-4,-41,8,1.5,'#ede2d8');
      round(xx-6,-25,12,26,2,'#fff0d4');
      rect(xx-4,-23,8,21,'#88a5b8')
    }
    rect(-43,-68,86,83,'#dc9c86');
    fill('M-52 -58 L0 -90 L52 -58Z','#fff3d6');fill('M-36 -63 L0 -85 L36 -63Z','#dca087');
    rect(-46,-59,92,6,'#fff2d9');
    for(let j=-2;j<=2;j++)rect(j*18-3,-53,6,54,'#fff3db');
    c.restore()
  }
  function tower(){
    rect(-19,-154,38,168,'#da9380');rect(-20,-154,8,165,'#e9a486');
    rect(14,-152,6,157,'#ce8575');
    rect(-16,-128,32,3,'#f0b799');rect(-19,-76,38,5,'#fae3bd');
    for(let j=-1;j<=1;j++)round(j*8-2.5,-120,5,26,2.5,'#8e8990');
    oval(0,-143,13,13,'#a87c71');oval(0,-143,11,11,'#fff9de');
    stroke('M-6 -149 L0 -143 L5 -147','#718392',1.9);
    rect(-23,-163,46,6,'#fff3d8');rect(-19,-167,38,5,'#d3af9a');
    rect(-15,-190,30,23,'#8995a0');
    for(let j=-1.5;j<=1.5;j++)rect(j*9-2,-190,4,23,'#fff1d1');
    rect(-20,-191,40,4,'#fff8df');
    fill('M-21 -191 L-11 -200 Q-4 -207 0 -229 Q4 -207 11 -200 L21 -191Z','#5f8196');
    fill('M-20 -191 L-10 -200 L0 -224 L0 -191Z','#8eafbf');
    rect(-1,-244,2,18,'#7593a9');
    fill('M0 -244 Q8 -248 24 -240 Q13 -241 0 -234Z','#fa9066');
  }
  tile(1330,w*.77-x*14,740,()=>{
    c.save();c.translate(0,367);tower();hall(1,0);c.translate(-545,0);hall(.81,0);c.restore()
  });
  rect(0,110,w,270,L(0,110,0,380,'rgba(234,248,255,.16)','rgba(234,248,255,.4)'));
  function tree(cx,cy,r,tone){
    c.save();c.translate(cx,cy);c.scale(r,r);
    round(-.065,-1,.13,1.1,.06,'#829c96');
    oval(-.22,-1.4,.63,.79,tone);oval(.31,-1.39,.52,.68,tone);oval(0,-1.85,.55,.69,tone);
    oval(-.20,-1.95,.40,.42,'#fffaad29');
    stroke('M0 -.25 V-1.46 M0 -.74 L-.37 -1.21 M0 -.99 L.32 -1.43','#568d944a',.076);
    c.restore()
  }
  tile(797,43-x*28,840,()=>{
    [[0,33],[36,43],[76,21],[211,26],[234,21],[455,31],[524,20],[599,25],[752,21]].forEach(([xx,r],i)=>tree(xx,377,r,['#8ec9bc','#78b6b5','#abcfa6'][i%3]))
  });
  rect(0,373,w,21,'#a5d1ad');rect(0,380,w,3,'#d8edb8');
  tile(871,-x*40,880,()=>{
    for(let j=0;j<23;j++){
      const r=10+6*Math.cos(92*j);
      oval(j*38,379,25,r,['#7fbbac','#89c6ae','#b0d49c'][j%3])
    }
  });
  rect(0,385,w,20,'#c1de9e');rect(0,388,w,2,'#e1f3c3');
  rect(0,399,w,3,'#fefff7');rect(0,402,w,3,'#8ab6c6');
  rect(0,405,w,135,L(0,405,0,H,'#99c7e2','#80b7de','#69a8d5'));
  rect(0,414,w,2,'#e4f5fe');rect(0,462,w,3,'#f2fdff');rect(0,467,w,1,'#70add8');
  rect(0,522,w,5,'#c6e7fa');
}
function road(c,w,org,scale){
  c.textAlign='center';c.textBaseline='middle';
  const start=Math.floor(-org/scale)-1,end=Math.ceil((w-org)/scale)+1;
  for(let i=start;i<end;i++){
    let x=org+i*scale;
    c.fillStyle='#edfaff';c.fillRect(x-1.1,463,2.2,13);
    for(let j=1;j<5;j++)c.fillRect(x+j*.2*scale-.8,463,1.6,6);
    c.fillStyle='#f7fcff';c.font='bold 15px -apple-system, "Segoe UI", Arial, sans-serif';
    c.fillText(i+' m',x,491);
  }
}
function face(c,t){
  const {fill,stroke,oval,R,L}=t;
  const hood='M-75 -182 C-79 -220 -180 -220 -190 -358 C-200 -475 -137 -566 -23 -566 C102 -566 178 -508 177 -387 C177 -303 152 -269 105 -232 Q81 -213 76 -163 Q6 -194 -75 -182 Z';
  fill(hood,R(-117,-504,316,'#ffac54','#ff7926','#fb5b06','#bf3e05'));
  stroke('M-188 -387 C-185 -510 -107 -584 17 -561','#ffce824d',5);
  fill('M-49 -400 C-29 -537 58 -580 128 -509 C181 -453 188 -351 148 -274 Q133 -256 107 -234 Q78 -212 76 -169 Q-18 -218 -43 -295 C-52 -331 -57 -361 -49 -400Z',L(80,-540,5,-188,'#ffad4c','#ff6805','#db4303'));
  fill('M-29 -328 L54 -280 L79 -232 L61 -171 L4 -200Z','#892905');
  fill('M-35 -270 L53 -282 L59 -190 L6 -202Z',L(0,-233,0,-180,'#974427','#f5a064'));
  fill('M-40 -355 C-51 -455 11 -530 95 -515 C149 -501 167 -446 168 -374 C170 -278 165 -224 79 -224 L13 -225 Q-34 -251 -40 -355Z',R(137,-327,165,'#ffe0bb','#ffc398','#f59962','#cc6041'));
  // Hair is one silhouette with a small number of broad locks.
  fill('M-37 -279 C-66 -339 -39 -477 42 -509 C84 -526 176 -516 190 -401 C157 -364 127 -380 98 -407 Q74 -396 74 -362 Q65 -329 34 -334 Q28 -300 -4 -258Z',L(0,-488,0,-260,'#39282a','#371f20','#1d1012'));
  fill('M-31 -364 Q-34 -303 -4 -259 Q32 -290 42 -354Z',R(-11,-322,84,'#473131','#201415'));
  // The cut of the hood follows the cheek and ends at the single V neckline.
  const rim='M76 -173 C45 -223 -54 -245 -50 -367 C-45 -483 30 -560 109 -522 Q147 -506 154 -484';
  stroke(rim,'#a0350b4d',31);stroke(rim,L(-40,-526,44,-175,'#ffb264','#ff7115','#e94700'),24);
  stroke('M-58 -372 C-49 -496 33 -576 119 -528','#ffcc7b77',4);
  fill('M73 -460 C76 -542 174 -526 197 -440 Q202 -417 215 -412 C215 -383 163 -362 127 -398 C103 -416 110 -447 73 -460Z',R(154,-481,105,'#554045','#382326','#241517'));
  fill('M-33 -358 Q-25 -492 77 -514 C113 -513 132 -472 105 -420 Q82 -395 87 -349 C67 -323 3 -329 -33 -358Z',R(55,-444,111,'#51383b','#392426','#241514'));
  stroke('M95 -380 Q115 -404 134 -386','#321e20',13);
  oval(128,-332,13,28,L(112,-355,135,-307,'#39272c','#21151a'));
  oval(123,-346,4.4,5.9,'#fffbee');
  stroke('M134 -286 Q141 -269 154 -280','#321d1c',5.6);
  stroke('M102 -294 l-5 11 M86 -294 l-6 10','#ff7744',11);
}
function body(c,t) {
  const {fill,stroke,L,R}=t;
  fill('M-88 7 Q-95 -72 -84 -141 Q-78 -215 -4 -209 Q72 -218 86 -157 Q101 -104 94 -5 Q94 11 84 11 L-77 11 Q-87 11 -88 7Z',L(-99,-74,96,-85,'#ce3e00','#f75706','#ff720b','#ff7f26','#f96006'));
  fill('M-88 -24 L88 -29 L94 -3 Q94 11 84 11 L-77 11 Q-87 11 -88 7Z',L(0,-29,0,12,'#ed500100','#c83b036d'));
  fill('M-88 5 C-52 10 54 4 91 6 L82 13 H-75Z','#6526093d');
  const pocket='M48 -37 Q58 -51 65 -83 Q66 -96 78 -96 H93 Q101 -96 101 -83 L105 -36 Q105 -20 95 -20 H58 Q41 -21 48 -37';
  c.save();c.translate(-2,5);fill(pocket,'#ad310635');c.restore();
  fill(pocket,L(65,-96,70,-18,'#ff8a2c','#ff6714','#f66510','#dc4507'));
  stroke('M49 -43 Q60 -68 66 -90 Q68 -96 81 -95 H91','#ffb56563',3);
}
function arm(c,t,a,back){
  const {fill,stroke,oval,R,L,round}=t;
  c.save();c.translate(back?29:-22,-151);
  c.rotate(-a);
  c.translate(0,96);c.rotate(-.29);c.translate(0,-96);
  oval(0,185,37,43,back?L(-20,176,30,208,'#ec8652','#ffc097'):R(-16,177,52,'#ffeaca','#ffbf91','#e98950'));
  oval(26,182,14,18,R(29,175,21,'#ffdbb2','#ff9866'));
  round(-43,119,86,43,10,back?'#ce4004':L(-41,128,31,148,'#ff9841','#fb690d','#db4300'));
  c.translate(0,96);c.rotate(.29);c.translate(0,-96);
  const sleeve='M-47 -4 Q-31 -64 28 -34 Q53 -23 50 10 C44 49 40 68 55 114 Q63 136 43 142 L-23 158 Q-47 160 -49 137 C-60 82 -63 41 -47 -4Z';
  if(!back){c.save();c.translate(8,3);fill(sleeve,'#98310538');c.restore()}
  fill(sleeve,back?L(-40,92,52,99,'#c33900','#f15602','#ff7612'):L(-55,44,47,48,'#ff9f40','#ff7418','#ff6404','#eb5000','#c93400'));
  c.restore()
}
function shoe(c,t,heel,toe,back) {
  c.save();c.translate(heel[0],heel[1]);c.rotate(Math.atan2(toe[1]-heel[1],toe[0]-heel[0]));
  const {fill,stroke,round,L}=t;
  const len=Math.hypot(toe[0]-heel[0],toe[1]-heel[1]);
  c.scale(len/60||1,1);
  round(-20,-62,53,51,10,back?'#d5b197':'#ffe6cf');
  fill('M-26 -3 Q-34 -30 -26 -54 Q-6 -44 26 -50 Q36 -51 40 -38 C64 -35 92 -32 87 -5 Q84 13 53 14 L-5 13 Q-18 11 -26 -3Z',L(0,-54,0,11,...(back?['#e1baa5','#ffe0c9','#f3ceb8']:['#ffddc2','#fff9ec','#ffead8'])));
  fill('M-26 -4 Q-20 18 0 18 H60 Q84 18 87 -4Z',L(0,2,0,18,back?'#e85306':'#ff8530',back?'#c23904':'#ef5705'));
  stroke('M-24 -5 H85',back?'#ffe7d1':'#fff8ec',4);
  c.translate(21,-46);c.rotate(.13);round(-4,-3,38,17,7,'#9c604228');round(-4,-7,38,17,7,L(0,-7,0,10,'#fffef7','#ffe5ce'));
  c.restore()
}
function joints(c,t,hip,leg,back){
  const {round,oval,L,R}=t;
  const [k,a,heel,toe]=leg;
  const base=back?'#0b1831':'#13294b',mid=back?'#172f55':'#254474',light=back?'#233a5b':'#385683';

  function section(from,to,r1,r2,start,end){
    const d=Math.hypot(to[0]-from[0],to[1]-from[1]);
    c.save();c.translate(...from);c.rotate(Math.atan2(to[1]-from[1],to[0]-from[0])-PI*.5);
    const g=L(-r1,0,r1,0,light,mid,base,base,'#0a1630');
    c.beginPath();
    c.moveTo(-r1,start);c.lineTo(-r2,d+end);c.lineTo(r2,d+end);c.lineTo(r1,start);c.closePath();
    c.fillStyle=g;c.fill();oval(0,start,r1,r1*.63,g);oval(0,d+end,r2,r2*.65,g);
    c.restore()
  }
  const width=back?39:44;
  c.save();c.translate(...a);
  c.rotate(Math.atan2(a[1]-k[1],a[0]-k[0])-PI*.5);
  round(-19,-48,38,47,12,L(-19,-25,19,-25,back?'#e4bda6':'#ffe0c5',back?'#ffe1cc':'#fff5e6'));
  c.restore();
  shoe(c,t,heel,toe,back);
  section(k,a,width,width-5,-4,-69);
  section(hip,k,width+1,width,-6,1);

  c.save();c.translate(...a);
  c.rotate(Math.atan2(a[1]-k[1],a[0]-k[0])-PI*.5);
  round(-width+9,-63,(width-9)*2,29,7,L(-width,-50,width,-50,base,mid,mid,base,base));
  round(-width+9,-63,(width-9)*2,29,7,L(0,-63,0,-33,'#08132c9f','#09162b00','#09162b20'));
  c.restore()
}
function puppet(c,t,hip,shoulder,legs){
  c.save();c.translate(...hip);
  const theta=Math.atan2(shoulder[0]-hip[0],hip[1]-shoulder[1]);
  const walk=legs.map(([k,a])=>Math.atan2((k[0]+a[0])/2-hip[0],(k[1]+a[1])/2-hip[1]));
  const swing=clamp((walk[0]-walk[1])*.59,-.93,.93);
  c.rotate(theta);arm(c,t,swing+.04,true);c.restore();
  joints(c,t,hip,legs[1],true);
  joints(c,t,hip,legs[0],false);
  c.save();c.translate(...hip);c.rotate(theta);
  body(c,t);face(c,t);arm(c,t,-swing-.24,false);c.restore();
}
function raw(c,t,hip,shoulder,legs){
  const {oval}=t;
  for (const i of [1,0]) {
    const [k,a,heel,toe]=legs[i];
    c.strokeStyle=i?'#396cc2':'#ee630f';
    c.beginPath();c.moveTo(...hip);c.lineTo(...k);c.lineTo(...a);c.lineTo(...heel);c.lineWidth=23;c.stroke();
    c.beginPath();c.moveTo(...heel);c.lineTo(...toe);c.lineWidth=36;c.stroke();
    for(const q of [a,k])oval(...q,6,6,'white');
  }
  c.strokeStyle='#162f50';c.lineWidth=30;c.beginPath();c.moveTo(...hip);c.lineTo(...shoulder);c.stroke();
  for(const q of [hip,shoulder])oval(...q,8,8,'white')
}
window.drawB2=function(c,w,h,pose,mode='b2'){
  if(!pose || !w || !h)return;
  c.save();
  const k=h/540,W=w/k;
  c.scale(k,k);c.lineJoin='round';c.lineCap='round';
  const t=toolkit(c), cam=Number.isFinite(pose.camera)?pose.camera:pose.hip[0];
  campus(c,W,cam,t);
  const scale=131,origin=W*.46-cam*scale;
  road(c,W,origin,scale);
  c.translate(origin,440);c.scale(scale/300,scale/300);
  const point=([x,z])=>[300*x,-300*z];
  const hip=point(pose.hip),sh=point(pose.shoulder),legs=pose.legs.map(l=>l.map(point));
  for(const l of legs){
    const x=.5*(l[2][0]+l[3][0]),z=-.5*(l[2][1]+l[3][1]);
    c.save();c.translate(x,0);c.scale(1,.14);
    c.globalAlpha=clamp(.35-z*.0016,.07,.29);
    t.oval(0,0,132,132,t.R(0,0,132,'#17365b','#18437870','#25527700'));
    c.restore()
  }
  if(mode==='raw')raw(c,t,hip,sh,legs);else puppet(c,t,hip,sh,legs);
  c.restore()
}
})();
