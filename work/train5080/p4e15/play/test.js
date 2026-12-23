/* Offline regression check. Execute the bundled renderer and the player against the embedded trajectories.
 * No DOM library or network is needed. Supply a fixture path to test a temporary archive locally.
 */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {createCanvas,loadImage} = require('@napi-rs/canvas');
const fixture = process.argv[2];
const page = fixture || path.resolve(__dirname,'../../../../outputs/Train5080/Phase4E15/Replay.html');
const markup = fs.readFileSync(page,'utf8');
const [art, clips, player] = Array.from(markup.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g),m=>m[1]);
assert.equal(art, fs.readFileSync(path.resolve(__dirname, '../../p4e11/view/art.js'),'utf8'));
assert(!/%[A-Z]+%/.test(markup));
assert(markup.includes("default-src 'none'; img-src data:"));
const records = JSON.parse(clips);
const [baseline, plan] = records;
const end = plan.length - 1;
assert.equal(end,2);
assert.equal(baseline.length,plan.length);
for(const tracks of records)for(const track of tracks)assert.equal(track.length,200);
assert.deepEqual(baseline[0],plan[0]);
assert.equal(baseline[0].at(-1).episode,1);
assert.equal(baseline[2].at(-1).episode,4);
assert.equal(markup.includes('TEMPORARY TEST FIXTURE'),!!fixture);
assert(!markup.split('<script>')[0].includes('R1'));
assert(markup.includes('LR 0.0001'));
assert(markup.includes('LR 0.0003'));
assert.equal((markup.match(/<tr id="score/g)||[]).length,8);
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
for (const [_,id,label] of markup.matchAll(/<button id="(step\d+)"[^>]*>([^<]+)<\/button>/g)) {
  nodes[id].textContent = label;
}
for(let i=0; i<=end; i++)assert.equal(nodes['step'+i].textContent,(6+2*i)+'M');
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
  assert.equal(nodes.description.textContent.split(' · ')[1],nodes['step'+i].textContent+' steps each');
  for (const a of [0,1]) {
    assert.equal(nodes['stepCount'+a].textContent,nodes['step'+i].textContent);
    assert.equal(nodes['lr'+a].textContent,a&&i?'LR 0.0001':'LR 0.0003');
    for(let j=0; j<=end; j++) {
      const m = 6+2*j;
      for (const held of (m===10 ? [0,1] : [0]))
        assert.equal(nodes['score'+a+m+held]['data-selected'],j===i?'yes':'no');
    }
    const track = records[a][i], f=track[n], d=draws.at(-2+a);
    assert.equal(d.id,'scene'+a);
    assert.equal(d.mode,'both');
    assert.equal(JSON.stringify(d.pose),JSON.stringify(f));
    assert.equal(nodes['ep'+a].textContent,'Episode '+f.episode);
    assert.equal(nodes['reset'+a].hidden,track[Math.max(0,n-10)].episode===f.episode);
    assert.equal(nodes['height'+a].textContent,((f.hip[1]+f.shoulder[1])/2).toFixed(2));
    assert.equal(nodes['tilt'+a].textContent,(Math.abs(f.tilt)<.05?0:f.tilt).toFixed(1)+'°');
    assert.equal(nodes['speed'+a].textContent,f.speed.toFixed(2));
    assert.equal(nodes['contact'+a].textContent,['None','Right','Left','Both'][Number(f.contact[0])+2*Number(f.contact[1])]);
  }
}
function checkRibbon(a,i){
  const ctx = nodes['ribbon'+a].getContext('2d');
  const track = records[a][i];
  for (const [n,f] of track.entries()) {
    const x = n*5;
    for (const [k,y,ink] of [[0,32,[255,129,46]], [1,8,[78,169,255]]]) {
      const pixel = [...ctx.getImageData(x+2,y,1,1).data].slice(0,3);
      assert.deepEqual(pixel,f.contact[k]?ink:[233,240,246]);
    }
    if (n && track[n-1].episode !== f.episode)
      assert.deepEqual([...ctx.getImageData(x,20,1,1).data],[168,43,51,255]);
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
  check(end,0);
  raf(1);raf(201);check(end,5);
  nodes.play.onclick();assert.equal(nodes.playText.textContent,'Play');
  raf(1000);check(end,5);
  nodes.next.onclick();check(end,6);
  nodes.back.onclick();check(end,5);
  nodes.rate0.onclick();nodes.play.onclick();raf(2000);raf(2800);check(end,10);
  nodes.scrub.oninput({target:{value:'199'}});check(end,199);nodes.next.onclick();check(end,0);
  nodes.ribbon1.onpointerdown({pointerId:100,clientX:325});check(end,100);
  listeners.keydown({target:{tagName:'BODY'},code:'ArrowRight',preventDefault(){}});check(end,101);
  listeners.resize();check(end,101);listeners['ab-ready']();check(end,101);
  for(let i=0;i<=end;i++){
    step(i);checkRibbon(0,i);checkRibbon(1,i);
    for(let n=0;n<200;n++) {
      window.renderFrame(n);
      check(i,n);
    }
  }
  window.renderFrame(114);
  const both = createCanvas(1290,384);
  for(const arm of [0,1])both.getContext('2d').drawImage(nodes['scene'+arm],650*arm,0);
  fs.writeFileSync(path.resolve(fixture?path.dirname(fixture):__dirname,'verified-pair.png'),both.toBuffer('image/png'));
  console.log('Verified '+(400*plan.length)+' panel frames, contacts, independent episode resets, playback rates and synchronized seek. '+(fixture?'Temporary fixtures.':'Phase 4E.15 output.'));
}
main().catch(err=>{console.error(err);process.exitCode=1});
