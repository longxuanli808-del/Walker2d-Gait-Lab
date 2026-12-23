const {createCanvas}=require('../export/node_modules/@napi-rs/canvas');
global.window={};require('./art.js');
const frames=require('../../../../outputs/Train5080/B2/player/data/clip-2000000.json').frames;
const w=610,h=344,c=createCanvas(2*w,3*h),g=c.getContext('2d');
[0,20,40,60,80,110].forEach((j,i)=>{
 g.save();g.translate(i%2*w,Math.floor(i/2)*h);g.beginPath();g.rect(0,0,w,h);g.clip();
 window.drawAB(g,w,h,frames[j],'b2');g.restore()
});
require('fs').writeFileSync('ab/arttest.png',c.toBuffer('image/png'));
