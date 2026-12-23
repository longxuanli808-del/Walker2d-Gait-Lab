const {createCanvas,Path2D}=require('../export/node_modules/@napi-rs/canvas');
global.Path2D=Path2D;
global.window={};
require('../player/art.js')
const canvas=createCanvas(960,540);
const ctx=canvas.getContext("2d");
let legs=[[[0,.56],[0,.06],[0,.06],[.2,.06]],[[0,.56],[0,.06],[0,.06],[.2,.06]]];
let standing={hip:[0,1.01],shoulder:[0,1.41],legs,camera:0};
let stride={hip:[0,.89],shoulder:[.04,1.285],legs:[[[.28,.53],[.49,.06],[.49,.06],[.685,.10]],[[-.13,.47],[-.52,.15],[-.52,.15],[-.34,.06]]],camera:.02};
let fall={hip:[0,.66],shoulder:[.32,.875],legs:[[[.29,.35],[-.1,.06],[-.1,.06],[.1,.06]],[[.28,.32],[-.14,.05],[-.14,.05],[.06,.05]]],camera:.16};
[standing,stride,fall].forEach((p,i)=>{
window.drawB2(ctx,960,540,p,"b2");
require('fs').writeFileSync('p'+i+'.png',canvas.toBuffer('image/png'));
});
