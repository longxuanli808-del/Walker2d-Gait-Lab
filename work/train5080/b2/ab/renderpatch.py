from pathlib import Path
import base64
r=Path('art-grid.js').read_text()
src=base64.b64encode(Path('mujoco.png').read_bytes()).decode('ascii')
r=r.replace('All lengths on the ruler and all joints','All joints')
r=r.replace('const lim=',"""// Rendered in Walker2d-v5 with all actor geoms hidden. A translating pinhole
// camera on a horizontal, repeating plane has a linear disparity in screen y.
window.abSky='data:image/png;base64,"""+src+"""';
let background=null;
if(typeof Image!=='undefined'){
  const im=new Image();
  im.onload=()=>{background=im;window.dispatchEvent(new Event('ab-ready'))};
  im.src=window.abSky
}
const lim=""")
r=r[:r.index(' rect(0,0,w,540,')]+""" const bg=background||window.abBack;
 if(bg){
  const phase=cam+.06*w/s, dx=phase-(4/3)*Math.round(phase*.75);
  const shear=dx*.93969262/(1.48+4.7*.34202014);
  c.save();c.transform(1,0,-shear,1,.5*w-768+shear*32.75,0);
  c.drawImage(bg,0,0);c.restore()
 }else rect(0,0,w,540,'#2c404f');
"""+r[r.index(' c.translate(left,h)'):]
Path('art.js').write_text(r)
r=Path('index.html').read_text().replace('resize();updateButtons();requestAnimationFrame(tick);poll();',"window.addEventListener('ab-ready',resize);resize();updateButtons();requestAnimationFrame(tick);poll();")
r=r.replace('B2 手臂仅作装饰。','B2 头部与摆臂仅供展示，膝踝跟随真实关节。')
Path('index.html').write_text(r)
r=Path('movie.js').read_text()
if 'window.abBack=' not in r:
 r=r.replace('for(let i=0;i<steps.length;i++){',"""(async()=>{
window.abBack=await require('../export/node_modules/@napi-rs/canvas').loadImage(window.abSky);
for(let i=0;i<steps.length;i++){""")+'\n})().catch(e=>{console.error(e);process.exit(1)});\n'
 Path('movie.js').write_text(r)
