const fs=require('fs'),vm=require('vm'),{loadImage,createCanvas}=require('../export/node_modules/@napi-rs/canvas');
const rig=require('./rig.json');vm.runInThisContext(fs.readFileSync(__dirname+'/scene.js','utf8'));
(async()=>{
 const map=await loadImage(__dirname+'/atlas.png');
 let c=createCanvas(1536,1024),g=c.getContext('2d');
 studio(g,1536,1024);
 sixDraw(g,rig,map,393,510,639,0,.08,null);
 sixDraw(g,rig,map,1140,510,639,.71,.145,.5);
 fs.writeFileSync(__dirname+'/front.png',c.toBuffer('image/png'));
 let test=createCanvas(1300,860),ctx=test.getContext('2d');
 studio(ctx,1300,860);
 for(let j=0;j<8;j++)sixDraw(ctx,rig,map,162+j%4*325,208+Math.floor(j/4)*430,235,(j+1)*Math.PI/4,.14+(j%4)*.12,j/5);
 fs.writeFileSync(__dirname+'/all.png',test.toBuffer('image/png'));
})()
