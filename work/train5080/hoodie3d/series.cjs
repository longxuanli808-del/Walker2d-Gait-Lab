const paint=require('./paint.cjs'),fs=require('fs'),sharp=require('sharp');
const make=async()=>{
fs.mkdirSync('shots',{recursive:true});
for(let pose of ['stand','stride','hello']){
 let start=Date.now();
 for(let yaw=0;yaw<360;yaw+=5){
  const path='shots/'+pose+yaw+'.webp';
  if(fs.existsSync(path))continue;
  const cx=pose==='hello'?0.092*Math.cos(yaw*Math.PI/180):0;
  const shot=paint(pose,yaw,8,736,896,2,5,1.708,.713,cx);
  await shot.webp({quality:89,effort:3}).toFile(path);
  if(yaw%60===0)console.log(pose,yaw,Date.now()-start)
 }
}
};
make().catch(e=>{console.error(e);process.exitCode=1});
