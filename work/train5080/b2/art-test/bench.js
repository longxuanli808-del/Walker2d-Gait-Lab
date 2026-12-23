const {createCanvas,Path2D}=require('../export/node_modules/@napi-rs/canvas');
global.Path2D=Path2D;
global.window={};
require('../player/art.js');
const frames=require('../export/scratch/data/clip-0.json').frames;
const canvas=createCanvas(1280,720);
const c=canvas.getContext("2d");
for(const mode of ['raw','b2']){
  let start=performance.now();
  for(let i=0;i<150;i++){
    let p=frames[i%frames.length];p.legs.forEach(l=>l[1]=l[2]);
    window.drawB2(c,1280,720,p,mode);canvas.data();
  }
  console.log(mode, 150000/(performance.now()-start));
  require('fs').writeFileSync(mode+'.png',canvas.toBuffer('image/png'));
}
