global.window={};const T=require('../three/three.min.js');require('../player/model3d.js');
const frames=require('../../../../outputs/Train5080/B2/player/data/clip-2000000.json').frames;
let model=window.makeB2Model(T);let box=new T.Box3(),sum=0,n=0;
const {createCanvas}=require('../export/node_modules/@napi-rs/canvas');
let size=524,scale=163;
const V=T.Vector3,cam=new V(),right=new V(),up=new V();
const canv=createCanvas(size*3,size),ctx=canv.getContext('2d');
ctx.fillStyle='#cbe7fe';ctx.fillRect(0,0,size*3,size);
let sun=new V(.63,1,.98).normalize();
function render(col,dir,idx){
 model.update(frames[idx]);model.root.updateMatrixWorld(true);
 cam.copy(dir).normalize();right.crossVectors(new V(0,1,0),cam).normalize();up.crossVectors(cam,right).normalize();
 const im=ctx.getImageData(size*col,0,size,size),pixels=im.data;
 const zbuf=new Float64Array(size*size).fill(-100);
 model.root.traverse(o=>{
  if(!o.isMesh)return;
  const g=o.geometry,points=[],norms=[],nm=new T.Matrix3().getNormalMatrix(o.matrixWorld);
  const base=o.material.color.clone().convertLinearToSRGB().toArray().map(c=>Math.round(c*255));
  for(let i=0;i<g.attributes.position.count;i++){
   const v=new V().fromBufferAttribute(g.attributes.position,i).applyMatrix4(o.matrixWorld).sub(new V(0,1.45,0));
   points.push([v.dot(right)*scale+size/2,size/2-v.dot(up)*scale,v.dot(cam)]);
   const n=new V().fromBufferAttribute(g.attributes.normal,i).applyNormalMatrix(nm);
   norms.push(.73+.36*n.dot(sun));
  }
  const index=g.index.array;
  for(let i=0;i<index.length;i+=3){
   let a=index[i],b=index[i+1],c=index[i+2],A=points[a],B=points[b],C=points[c];
   let ux=B[0]-A[0],uy=B[1]-A[1],vx=C[0]-A[0],vy=C[1]-A[1],d=ux*vy-uy*vx;
   if(d>=0)continue;
   for(let y=Math.max(0,Math.ceil(Math.min(A[1],B[1],C[1])));y<=Math.min(size-1,Math.max(A[1],B[1],C[1]));y++)
   for(let x=Math.max(0,Math.ceil(Math.min(A[0],B[0],C[0])));x<=Math.min(size-1,Math.max(A[0],B[0],C[0]));x++){
    let u=((x-A[0])*vy-(y-A[1])*vx)/d,v=(ux*(y-A[1])-uy*(x-A[0]))/d,w=1-u-v;
    if(u<0||v<0||w<0)continue;
    let p=x+y*size,z=w*A[2]+u*B[2]+v*C[2];if(z<=zbuf[p])continue;
    zbuf[p]=z;
    let t=w*norms[a]+u*norms[b]+v*norms[c];
    for(let ch=0;ch<3;ch++)pixels[4*p+ch]=t*base[ch];
   }
  }
 });
 ctx.putImageData(im,col*size,0);
}
render(0,new V(1,.02,0),0);
render(1,new V(.75,.08,1),80);
render(2,new V(.03,.03,1),40);
require('fs').writeFileSync('art-test/raster.png',canv.toBuffer('image/png'));
