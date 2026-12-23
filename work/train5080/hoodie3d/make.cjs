const fs=require('fs'),T=require('../b2/three/three.min.js'),m=require('./model.js')(T);
const out='../../../outputs/Train5080/B2-Humanoid/';
if(fs.existsSync('export.cjs'))console.log(require('./export.cjs')(m.root,out+'B2-Humanoid.glb'));
for(let pose of ['stand','stride','hello']){
 m.pose(pose);let data=[];
 m.root.traverse(o=>{
  if(!o.isMesh)return;
  const geo=o.geometry, p=geo.attributes.position,n=geo.attributes.normal,mat=o.matrixWorld,norm=new T.Matrix3().getNormalMatrix(mat),idx=geo.index.array;
  const v=new T.Vector3();
  for(let i=0;i<idx.length;i+=3){
   data.push(...o.material.color.toArray());
   for(let k=0;k<3;k++){
     data.push(...v.fromBufferAttribute(p,idx[i+k]).applyMatrix4(mat).toArray(),...v.fromBufferAttribute(n,idx[i+k]).applyMatrix3(norm).normalize().toArray())
   }
  }
 });
 console.log(pose,data.length/21,new T.Box3().setFromObject(m.root,true));
 fs.writeFileSync(pose+'.f32',Buffer.from(new Float32Array(data).buffer));
}
