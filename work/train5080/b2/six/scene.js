'use strict';
function studio(ctx,W,H){
 const bg=ctx.createLinearGradient(0,0,0,H);
 bg.addColorStop(0,'#d5e4f7');bg.addColorStop(.57,'#ebf3fc');bg.addColorStop(1,'#c0d4ef');
 ctx.fillStyle=bg;ctx.fillRect(0,0,W,H);
 const a=ctx.createRadialGradient(.35*W,.39*H,.1*H,.35*W,.39*H,.78*Math.max(W,H));
 a.addColorStop(0,'#fbfdff60');a.addColorStop(.88,'#759ac017');a.addColorStop(1,'#7793bf20');
 ctx.fillStyle=a;ctx.fillRect(0,0,W,H)
}
function sixDraw(ctx,rig,map,cx,cy,scale,yaw,elev,time){
 const sa=Math.sin(yaw),ca=Math.cos(yaw),se=Math.sin(elev),ce=Math.cos(elev);
 const project=([x,y,z])=>[cx+scale*(x*ca-z*sa),cy+scale*((.686-y)*ce+(x*sa+z*ca)*se)];
 const dot=(v,u)=>v[0]*u[0]+v[1]*u[1]+v[2]*u[2],sub=(a,b)=>a.map((v,i)=>v-b[i]);
 const vCam=[sa*ce,se,ca*ce];
 const sun=[sa*.53-ca*.47,.705,ca*.53+sa*.47];
 let p={lift:0,angles:[0,0,0,0,0,0]};
 if(time!=null){
  const keys=rig.motion.frames,q=(time-Math.floor(time))*(keys.length-1),k=Math.floor(q),a=keys[k],b=keys[k+1],t=q-k;
  p={lift:a.lift*(1-t)+b.lift*t,angles:a.angles.map((v,i)=>v*(1-t)+b.angles[i]*t)}
 }
 const dirs={front:[[1,0,0],[0,1,0],[0,0,1]],back:[[-1,0,0],[0,1,0],[0,0,-1]],left:[[0,0,1],[0,1,0],[-1,0,0]],right:[[0,0,-1],[0,1,0],[1,0,0]],top:[[1,0,0],[0,0,-1],[0,1,0]],bottom:[[1,0,0],[0,0,1],[0,-1,0]]};
 function shade(x,z,w,h,a){
  const [X,Y]=project([x,0,z]);ctx.save();ctx.translate(X,Y);ctx.scale(scale*w,scale*h);
  const g=ctx.createRadialGradient(0,0,0,0,0,1);
  g.addColorStop(0,'rgba(16,38,78,'+a+')');g.addColorStop(.48,'rgba(21,42,83,'+a*.47+')');g.addColorStop(1,'rgba(43,71,117,0)');
  ctx.fillStyle=g;ctx.fillRect(-1,-1,2,2);ctx.restore();
 }
 const nodes=rig.parts.map(({name,center,pivot,size,uv},i)=>{
  const a=p.angles[i],c=Math.cos(a),s=Math.sin(a);
  function rot([x,y,z]){return [x,c*y-s*z,c*z+s*y]}
  function pos(q){const d=rot(sub(q,pivot));return [d[0]+pivot[0],d[1]+pivot[1]+p.lift,d[2]+pivot[2]]}
  const points=(x,y,z)=>pos([center[0]+x*size[0]/2,center[1]+y*size[1]/2,center[2]+z*size[2]/2]);
  return {pos,points,rot,uv,name};
 });
 shade(.03,-.045,.76,.101+.25*se,.145);
 for(const k of [4,5]){
  const ob=nodes[k],q=ob.points(0,-1,0);
  shade(q[0],q[2],.32,.042+.16*se,.17);
  for(const sign of [-1,1]){
   const v=ob.points(0,-1,sign*.89);
   shade(v[0],v[2],.151,.014+.08*se,.41*Math.exp(-28*Math.max(0,v[1])))
  }
 }
 function render(index){
  const ob=nodes[index];
  for(const [key,[X,Y,N]] of Object.entries(dirs)){
   const n=ob.rot(N);
   if(dot(vCam,n)<.00002)continue;
   function proj(x,y){return project(ob.points(...N.map((v,k)=>v+x*X[k]+y*Y[k])))}
   const a=proj(-1,1),b=sub(proj(1,1),a),d=sub(proj(-1,-1),a);
   const [u,v,r,s]=ob.uv[key];
   ctx.save();
   ctx.transform(b[0],b[1],d[0],d[1],a[0],a[1]);
   const gap=Math.min(.005,.40/(scale*.22));
   ctx.imageSmoothingEnabled=false;
   ctx.drawImage(map,u,v,r-u,s-v,-gap,-gap,1+gap*2,1+gap*2);
   let light=dot(n,sun),shade=Math.min(.5,Math.max(0,.191-.303*light));
   if(n[1] < -.3)shade+=.055;
   ctx.fillStyle='rgba(43,20,25,'+shade+')';ctx.fillRect(-gap,-gap,1+gap*2,1+gap*2);
   const ramp=ctx.createLinearGradient(0,0,.65,1);
   ramp.addColorStop(0,'rgba(255,235,190,'+Math.max(0,(light*.089+(n[1]>.8?.20:.012)))+')');
   ramp.addColorStop(.47,'rgba(255,214,149,'+(n[1]>.8?.11:0)+')');ramp.addColorStop(1,'rgba(40,15,18,.05)');
   ctx.fillStyle=ramp;ctx.fillRect(0,0,1,1);
   if(index===1 && key==='front'){
    const r=ctx.createLinearGradient(0,0,1,0);
    r.addColorStop(0,'rgba(96,28,0,.19)');r.addColorStop(.08,'rgba(93,33,0,0)');r.addColorStop(.94,'rgba(93,33,0,0)');r.addColorStop(1,'rgba(99,32,0,.18)');ctx.fillStyle=r;ctx.fillRect(0,0,1,1)
   }
   ctx.restore()
  }
 }
 for(const k of sa>=0?[2,4,5,1,3,0]:[3,5,4,1,2,0])render(k)
}

