/* Offline regression check. Execute the bundled renderer and the player against the embedded trajectories.
 * No DOM library or network is needed. Supply --demo to test Phase 4E.11 fixtures locally.
 */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {createCanvas,loadImage} = require('@napi-rs/canvas');
const demo = process.argv.includes('--demo');
const page = path.resolve(__dirname,demo?'demo.html':'../../../../outputs/Train5080/Phase4E12/Replay.html');
const markup = fs.readFileSync(page,'utf8');
const [art, clips, player] = Array.from(markup.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g),m=>m[1]);
assert.equal(art, fs.readFileSync(path.resolve(__dirname, '../../p4e11/view/art.js'),'utf8'));
assert(!/%[A-Z]+%/.test(markup));
assert(markup.includes("default-src 'none'; img-src data:"));
const records = JSON.parse(clips);
const nodes = {};
for (const [_,tag,before,id,after] of markup.matchAll(/<(\w+)\b([^<>]*)\bid="(\w+)"([^>]*)>/g)) {
  assert(!nodes[id], 'Duplicate id '+id);
  const node = tag==='canvas' ? createCanvas(+(after.match(/width="(\d+)"/)[1]),+(after.match(/height="(\d+)"/)[1])) : {};
  nodes[id] = Object.assign(node,{
    id, clientWidth:640, style:{setProperty(k,v){this[k]=v}}, setAttribute(k,v) {this[k]=v},
    getBoundingClientRect(){return {left:25,width:600}},setPointerCapture(){},hasPointerCapture(){return true}
  });
}
nodes.clips.textContent = clips;
for (let i=0; i<5; i++)nodes['step'+i].textContent = '+' + ((demo?10:18)+i*2) + 'M';
let raf,draws=[];
const listeners={};
const document = {hidden:false,addEventListener(k,f){listeners[k]=f},getElementById(id){assert(nodes[id],id);return nodes[id]}};
const window = {devicePixelRatio:1, addEventListener(k,f){listeners[k] = f}, requestAnimationFrame(f){raf=f}, matchMedia(){return {matches:false}}};
const context = vm.createContext({window,document});
const run=s=>vm.runInContext(s,context);
const step = i=>nodes['step'+i].onclick();
function check(i,n){
  assert.equal(nodes.scrub.value,n);assert.equal(nodes.now.textContent,(n/25).toFixed(2));
  assert.equal(nodes['step'+i]['aria-pressed'],'true');
  assert.equal(nodes.description.textContent.split(' · ')[1],nodes['step'+i].textContent+' steps since policy C');
  for (const a of [0,1]) {
    const track = records[a][i], f=track[n], d=draws.at(-2+a);
    assert.equal(d.id,'scene'+a);
    assert.equal(d.mode,'both');
    assert.equal(JSON.stringify(d.pose),JSON.stringify(f));
    assert.equal(nodes['ep'+a].textContent,'Episode '+f.episode);
    assert.equal(nodes['reset'+a].hidden,track[Math.max(0,n-10)].episode===f.episode);
    assert(Math.abs(Number(nodes['left'+a].textContent)-(f.legs[1][2][1]-.06)*100)<=.050001);
    assert(Math.abs(Number(nodes['right'+a].textContent)-(f.legs[0][2][1]-.06)*100)<=.050001);
  }
}
async function main(){
  run(art);
  window.abBack=await loadImage(window.abSky);
  const renderer=window.drawAB;
  window.drawAB=(ctx,w,h,p,mode)=>{
    draws.push({id:ctx.canvas.id,mode,pose:p});
    if(draws.length>4)draws.shift();
    renderer(ctx,w,h,p,mode);
  };
  run(player);
  assert(window.replayReady);
  check(4,0);
  raf(1);raf(201);check(4,5);
  nodes.play.onclick();assert.equal(nodes.playText.textContent,'Play');
  raf(1000);check(4,5);
  nodes.next.onclick();check(4,6);
  nodes.back.onclick();check(4,5);
  nodes.rate0.onclick();nodes.play.onclick();raf(2000);raf(2800);check(4,10);
  nodes.scrub.oninput({target:{value:'199'}});check(4,199);nodes.next.onclick();check(4,0);
  nodes.ribbon1.onpointerdown({pointerId:100,clientX:325});check(4,100);
  listeners.keydown({target:{tagName:'BODY'},code:'ArrowRight',preventDefault(){}});check(4,101);
  listeners.resize();check(4,101);listeners['ab-ready']();check(4,101);
  for(let i=0;i<5;i++){
    step(i);
    for(let n=0;n<200;n++) {
      window.renderFrame(n);
      check(i,n);
    }
  }
  window.renderFrame(114);
  const both = createCanvas(1290,384);
  for(const arm of [0,1])both.getContext('2d').drawImage(nodes['scene'+arm],650*arm,0);
  fs.writeFileSync(path.resolve(__dirname,demo?'test-pair.png':'verified-pair.png'),both.toBuffer('image/png'));
  // Validate independent reset handling inside this ephemeral test context.
  // Do not change the embedded records in the page or on disk.
  if(demo){
    const altered=JSON.parse(clips);
    for(const f of altered[1][4].slice(75))f.episode++;
    records[1][4] = altered[1][4];
    nodes.clips.textContent=JSON.stringify(altered);
    run(player);
    for(const i of [74,75,76,84,85]){window.renderFrame(i);check(4,i)}
    assert(nodes.reset0.hidden&&nodes.reset1.hidden);
  }
  console.log('Verified both poses and timing across all 2,000 frames, player controls, contact timelines and frame seek. '+(demo?'Synthetic reset check passed.':'Phase 4E.12 output.'));
}
main().catch(err=>{console.error(err);process.exitCode=1});
