const fs=require('fs'),vm=require('vm'),sharp=require('sharp'),assert=require('node:assert/strict');
const out='../../../outputs/Train5080/B2-Humanoid/';
const html=fs.readFileSync(out+'B2-3D.html','utf8');
const glb=fs.readFileSync(out+'B2-Humanoid.glb');
assert.equal(glb.readUInt32LE(0),0x46546c67);assert.equal(glb.readUInt32LE(8),glb.length);assert.equal(glb.readUInt32LE(4),2);
const length=glb.readUInt32LE(12), gl=JSON.parse(glb.subarray(20,20+length).toString()),bin=glb.subarray(28+length);
assert.equal(gl.buffers[0].byteLength,bin.length);assert(html.includes(glb.toString('base64')));
assert.equal(gl.nodes.length,100);
const reached=new Set();
function visit(i){
 assert(!reached.has(i));reached.add(i);const n=gl.nodes[i];
 for (const j of n.children||[])visit(j);
 if(n.mesh!==undefined)assert(gl.meshes[n.mesh]);
}
gl.scenes[0].nodes.forEach(visit);assert.equal(reached.size,gl.nodes.length);
let triangles=0;for(let node of gl.nodes.filter(n=>n.mesh!==undefined)){
 for(const p of gl.meshes[node.mesh].primitives){
 const a=gl.accessors[p.attributes.POSITION],n=gl.accessors[p.attributes.NORMAL],ind=gl.accessors[p.indices];
 assert.equal(n.count,a.count);assert.equal(ind.count%3,0);triangles+=ind.count/3;
 assert(gl.materials[p.material]);const b=gl.bufferViews[ind.bufferView];
 for(let i=0;i<ind.count;i++)assert(bin.readUInt16LE((b.byteOffset||0)+2*i)<a.count);
 }
}
assert.equal(triangles,53412);
const elems={};
const get=id=>elems[id]||=( {id,clientHeight:760,clientWidth:940,dataset:{},style:{},setPointerCapture(){},addEventListener(){},setAttribute(k,v){this[k]=v},querySelector(k){return get(this.id+' img')}} );
const poses=['stand','stride','hello'].map(p=>Object.assign(get(p),{dataset:{pose:p}})),views=['0','45','90','180'].map(y=>Object.assign(get(y),{dataset:{yaw:y}}));
let fn;
const ctx={console:{warn(){},error(){},log(){}},setInterval(cb){fn=cb;return 1},clearInterval(){fn=null},document:{getElementById:get,querySelectorAll(key){return key.includes('pose')?poses:views},addEventListener(){}},addEventListener(){},devicePixelRatio:1};
ctx.window=ctx;vm.createContext(ctx);
for(const m of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(m[1],ctx);
const run=x=>vm.runInContext(x,ctx);assert.equal(run('pose'),'stride');
const shots=new Set();
async function check(){
 for(const b of poses){
   b.onclick();
   for(let n=0;n<360;n+=5){
    get('yaw').value=n;get('yaw').oninput();assert.equal(get('angle').textContent,n+'°');
    assert.equal(get('photo').dataset.key,b.dataset.pose+n);
    const img=get('photo').src;
    assert(!shots.has(img));shots.add(img);
    const meta=await sharp(Buffer.from(img.split(',')[1],'base64')).metadata();
    assert.equal(meta.width,736);assert.equal(meta.height,896);
   }
   for(const v of views){v.onclick();assert.equal(get('angle').textContent,v.dataset.yaw+'°')}
 }
 get('turn').onclick();fn();assert.equal(run('yaw'),185);get('turn').onclick();assert.equal(fn,null);
 const stage=get('stage');stage.onpointerdown({pointerId:1,clientX:50,clientY:50});stage.onpointermove({pointerId:1,clientX:170,clientY:50});assert(run('yaw')<185);stage.onpointerup();
 get('closer').onclick();assert.equal(run('zoom'),1.15);get('reset').onclick();assert.equal(run('zoom'),1);
 const stub=run('THREE.WebGLRenderer');
 let draws=0;
 ctx.THREE.WebGLRenderer=class{constructor(o){this.domElement=o.canvas;this.shadowMap={}} setSize(w,h){this.domElement.width=w;this.domElement.height=h}getPixelRatio(){return 1}setPixelRatio(){}render(sc,cam){sc.updateMatrixWorld();cam.updateMatrixWorld();assert(sc.children.length>=6);assert(cam.projectionMatrix.elements.every(Number.isFinite));draws++}};
 get('orbit').onclick();assert(run('live'));
 for(const b of poses){b.onclick();for(const v of views){v.onclick();assert.equal(run('character.root.children[0].name'),'Hips')}}
 assert(draws>=16);
 get('studio').onclick();assert(!run('live'));
 run('renderer=null');ctx.THREE.WebGLRenderer=stub;get('orbit').onclick();assert(!run('live'));assert(get('orbit').disabled);
 console.log({uniqueWebP:shots.size,drawsWithMockRenderer:draws,nodes:reached.size,triangles,glbBytes:glb.length});
}
check().catch(e=>{console.error(e.stack.slice(0,500));process.exitCode=1});
