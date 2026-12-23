const paint=require('./paint.cjs'), sharp=require('sharp');
const dir='../../../outputs/Train5080/B2-Humanoid/';
async function poster(name,views,W,H){
  const images=[];
  for(let [p,ang,el,cx] of views){
    const b=await paint(p,ang,el,W,H,2,48,1.72,.713,cx).raw().toBuffer();
    images.push(b);
  }
  const width=W*views.length;
  const buffer=Buffer.alloc(width*H*3);
  for(let y=0;y<H;y++)for(let i=0;i<views.length;i++)images[i].copy(buffer,3*(y*width+i*W),3*y*W,3*(y+1)*W);
  const img=sharp(buffer,{raw:{channels:3,width,height:H}});
  await img.clone().png().toFile(dir+name+'.png');
  await img.resize({width:1120}).png().toFile(name+'-check.png');
}
async function main(){
 await poster('B2-Preview',[['hello',-16,7,.078],['stride',32,8,-.012]],910,1200);
 await poster('B2-Views',[['stand',0,1,0],['stand',-90,3,0],['stand',145,7,0]],680,1060);
}
main().catch(e=>{console.error(e);process.exitCode=1;});
