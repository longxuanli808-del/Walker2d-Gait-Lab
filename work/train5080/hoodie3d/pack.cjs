const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert/strict');
const dest='../../../outputs/Train5080/B2-Humanoid/';
const read=p=>fs.readFileSync(p,'utf8'),encode=p=>fs.readFileSync(p).toString('base64');
const data={};
for(const p of ['stand','stride','hello'])data[p]=Array.from({length:72},(_,i)=>encode('shots/'+p+(5*i)+'.webp'));
const files={GLB:encode(dest+'B2-Humanoid.glb'),LICENSE:read('../b2/three/LICENSE'),THREE:read('../b2/three/three.min.js'),MODEL:read('model.js'),SHOTS:JSON.stringify(data),PROGRAM:read('viewer.js')};
const html=read('viewer.html').replace(/@@([A-Z]+)@@/g,(_,k)=>files[k]);
assert(!html.includes('@@'));let count=0;
for(const m of html.matchAll(/<script>([\s\S]*?)<\/script>/g)){new vm.Script(m[1]);count++}
assert.equal(count,4);fs.writeFileSync(dest+'B2-3D.html',html);console.log('Viewer size',html.length)
