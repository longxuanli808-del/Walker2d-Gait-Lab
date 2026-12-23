const fs=require('fs'),path=require('path'),T=require('../b2/three/three.min.js'),m=require('./model.js')(T),sharp=require('sharp');
const cp=require('child_process');
function paint(pose,yaw,pitch,width,height,samples,light,zoom=1.66,cy=.712,cx=0) {
 m.pose(pose);
 const ft=[];
 for(let id of ['L','R']){
  const shoe=m.joints['Foot.'+id].getObjectByName('Outsole.'+id);
  for(const x of [-.041,.041])for(const z of [-.084,0,.084])ft.push(...new T.Vector3(x,-.015,z).applyMatrix4(shoe.matrixWorld).toArray());
 }
 const name=pose+'-'+yaw+'-'+width+'.raw';
 cp.execFileSync('./render',[pose+'.f32',name,width,height,yaw,pitch,samples,light,zoom,cy,cx,...ft].map(String));
 const data=fs.readFileSync(name);fs.unlinkSync(name);
 return sharp(data,{raw:{width,height,channels:3}});
}
module.exports=paint;
if(require.main===module){
 let [pose,yaw,pitch,w,h,s,n,out]=process.argv.slice(2);
 paint(pose,+yaw,+pitch,+w,+h,+s,+n).png().toFile(out);
}
