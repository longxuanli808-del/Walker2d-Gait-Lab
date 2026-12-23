/* Self-contained glTF 2.0 export of B2's block meshes, PBR materials and
 * rigid-part motion. Requires the local Three bundle, model and one recorded clip.
 * No viewers, network requests, headless browsers or system packages. */
'use strict';
const fs = require('node:fs'), crypto = require('node:crypto'), assert = require('node:assert/strict'), path = require('node:path');
const T = require('../three/three.min.js');
global.window={};
const script = path.resolve(__dirname, '../player/voxel.js');
require(script);
const clipFile = path.resolve(__dirname,'../../../../outputs/Train5080/B2/player/data/clip-2000000.json');
const hash = file => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const clip = JSON.parse(fs.readFileSync(clipFile,'utf8'));
assert.equal(clip.steps,2000000);assert.equal(clip.fps,25);assert.equal(clip.frames[0].episode,1);
const firstReset = clip.frames.findIndex(f=>f.episode!==1);
const frames = clip.frames.slice(0,firstReset<0?undefined:firstReset);
assert(frames.length>1);
frames.forEach((f,i)=>assert(f.sample===i*5 && f.episode===1));
const rig = (window.makeB2Voxel || window.makeB2Model || window.makeVoxelModel)(T);
rig.update(frames[0]); rig.root.updateMatrixWorld(true);
const out = {asset:{version:'2.0',generator:'B2 Voxel • rigid body animation export',extras:{
    source:'Walker2d-v5 · PPO · CPU × 128',policySteps:clip.steps,episode:1,seed:clip.seed,
    framesPerSecond:clip.fps,samples:frames.length,sourceSHA256:hash(clipFile),modelSHA256:hash(script),
    motion:'Measured planar motion in a horizontal tracking frame. Y up, +X forward. The depth, upper body styling and counter-swing of the arms are illustrative. No independent 3D policy.',
    lastFrameDistanceMeters:frames.at(-1).distance}},
    scene:0,scenes:[{name:'B2 Voxel • Campus runner',nodes:[0]}],nodes:[],meshes:[],materials:[],
    animations:[],buffers:[{}],bufferViews:[],accessors:[]};
const widths={SCALAR:1,VEC3:3,VEC4:4};
const types={5123:Uint16Array,5125:Uint32Array,5126:Float32Array};
const parts=[];
let offset=0,triangles=0;
const pad=(n)=>(4-n%4)%4;
function pack(values,kind,component,bounds=false,target){
  const C=types[component], a=new C(values), w=widths[kind], n=a.length/w;
  assert(n>0 && Number.isInteger(n));
  assert(a.every(Number.isFinite));
  const view=out.bufferViews.push({buffer:0,byteOffset:offset,byteLength:a.byteLength,...(target?{target}:{})})-1;
  const accessor={bufferView:view,componentType:component,count:n,type:kind};
  if(bounds){
    accessor.min=Array(w).fill(Infinity);accessor.max=Array(w).fill(-Infinity);
    a.forEach((val,k)=>{const i=k%w;accessor.min[i]=Math.min(accessor.min[i],val);accessor.max[i]=Math.max(accessor.max[i],val)});
  }
  const block=Buffer.from(a.buffer);
  parts.push(block,Buffer.alloc(pad(block.length)));
  offset+=block.length+pad(block.length);
  return out.accessors.push(accessor)-1;
}
const colors={ffa154:'Orange thread',e95207:'Hood piping','2e466e':'Blue thread',d74c07:'Tread',fff9ed:'Welt',ff6108:'Hoodie orange',ff761a:'Soft trim',f55a09:'Sleeve knit',d74605:'Hood lining',b03706:'Seam',ffbd90:'Skin',ff7950:'Blush','162d54':'Navy joggers','1d355f':'Ankle cuff','302123':'Dark hair','372629':'Fringe','2a1b1c':'Brows and smile','24171b':'Eyes',fff7ea:'Cream strap',ffeedc:'Sneaker upper',ff6a11:'Orange sole',f1d9c1:'Tongue',fffbf1:'Catchlight'};
const mats=new Map(),geoRefs=new Map(),meshes=new Map();
function material(m){
  if(mats.has(m))return mats.get(m);
  assert(!Array.isArray(m)&&!m.map&&m.color&&m.visible);
  const mat={name:m.name||colors[m.color.getHexString()]||'B2 '+m.color.getHexString(),
    pbrMetallicRoughness:{baseColorFactor:[...m.color.toArray(),m.opacity],metallicFactor:m.metalness??0,roughnessFactor:m.roughness??1}};
  if(m.isMeshBasicMaterial){mat.extensions={KHR_materials_unlit:{}};out.extensionsUsed=['KHR_materials_unlit']}
  if(m.side===T.DoubleSide)mat.doubleSided=true;
  if(m.emissive?.getHex())mat.emissiveFactor=m.emissive.clone().multiplyScalar(m.emissiveIntensity).toArray();
  if(m.transparent)mat.alphaMode='BLEND';
  mats.set(m,out.materials.push(mat)-1);
  return mats.get(m);
}
function geometry(g){
  if(geoRefs.has(g))return geoRefs.get(g);
  const p=g.getAttribute('position'),n=g.getAttribute('normal');
  assert(!p.isInterleavedBufferAttribute&&!n.isInterleavedBufferAttribute);
  assert(p.count===n.count&&p.itemSize===3&&n.itemSize===3);
  const source=g.index?g.index.array:Array.from({length:p.count},(_,i)=>i);
  assert(source.length%3===0);
  const indices=[],a=new T.Vector3(),b=new T.Vector3(),c=new T.Vector3();
  // Several closed lofts repeat their poles. Cull the zero-area faces only.
  for(let i=0;i<source.length;i+=3){
    const u=source[i],v=source[i+1],w=source[i+2];
    assert(u<p.count&&v<p.count&&w<p.count);
    a.fromBufferAttribute(p,u);b.fromBufferAttribute(p,v);c.fromBufferAttribute(p,w);
    if(b.sub(a).cross(c.sub(a)).lengthSq()>1e-32)indices.push(u,v,w);
  }
  const descriptor={attributes:{POSITION:pack(p.array,'VEC3',5126,true,34962),NORMAL:pack(n.array,'VEC3',5126,false,34962)},
    indices:pack(indices,'SCALAR',p.count<65535?5123:5125,false,34963)};
  const color=g.getAttribute('color');
  if(color){
    assert(color.count===p.count && [3,4].includes(color.itemSize));
    const rgba=[];
    for(let j=0;j<color.count;j++){
      rgba.push(color.getX(j),color.getY(j),color.getZ(j));
      if(color.itemSize===4)rgba.push(color.getW(j));
    }
    assert(rgba.every(x=>x>=0&&x<=1));
    descriptor.attributes.COLOR_0=pack(rgba,'VEC'+color.itemSize,5126,false,34962);
  }
  geoRefs.set(g,descriptor);
  return descriptor;
}
function mesh(o,name){
  assert(!o.isInstancedMesh);
  assert(!!o.material.vertexColors===!!o.geometry.attributes.color);
  const ref=geometry(o.geometry),m=material(o.material);
  triangles+=out.accessors[ref.indices].count/3;
  const k=ref.indices+'@'+m;
  if(!meshes.has(k)) meshes.set(k,out.meshes.push({name,primitives:[{...ref,material:m}]})-1);
  return meshes.get(k);
}
const objects=[],ids=new Map(),names=new Set();
const partsByAddress={};
function register(o,addr){
  const base=o.name||(o.isMesh?out.materials[material(o.material)].name:partsByAddress[addr])||'Group';
  let name=base;for(let i=2;names.has(name);i++)name=base+' '+i;
  names.add(name);
  const node={name,translation:o.position.toArray(),rotation:o.quaternion.toArray(),scale:o.scale.toArray()};
  const id=out.nodes.push(node)-1;
  assert.equal(objects.length,id);ids.set(o,id);objects.push(o);
  if(o.isMesh)node.mesh=mesh(o,name);
  if(o.children.length)node.children=o.children.map((child,index)=>register(child,addr?addr+'.'+index:String(index)));
  return id;
}
register(rig.root,'');
const tracks=objects.map(()=>({translation:[],rotation:[],scale:[]}));
for(const pose of frames){
  rig.update(pose);rig.root.updateMatrixWorld(true);
  objects.forEach((o,i)=>{
    const track=tracks[i];
    track.translation.push(o.position.toArray()); track.scale.push(o.scale.toArray());
    let q=o.quaternion.clone().normalize().toArray();
    const prev=track.rotation.at(-1);
    if(prev&&q.reduce((s,x,i)=>s+prev[i]*x,0)<0)q=q.map(x=>-x);
    track.rotation.push(q);
  });
}
const animation={name:'B2 Voxel • 2,000,000 steps • evaluation 01',channels:[],samplers:[],extras:{loop:false,fps:clip.fps}};
const clock=pack(frames.map((_,k)=>k/clip.fps),'SCALAR',5126,true);
tracks.forEach((track,node)=>{
  for(const [key,values] of Object.entries(track)){
    if(!values.some(v=>v.some((x,i)=>Math.abs(x-values[0][i])>1e-9)))continue;
    const output=pack(values.flat(),key==='rotation'?'VEC4':'VEC3',5126);
    const sampler=animation.samplers.push({input:clock,output,interpolation:'LINEAR'})-1;
    animation.channels.push({sampler,target:{node,path:key}});
  }
});
assert(animation.channels.length>=16);
out.animations.push(animation);
out.buffers[0].byteLength=offset;
const header=Buffer.alloc(12),data=Buffer.concat(parts),text=Buffer.from(JSON.stringify(out));
const chunk=(bytes,code,padding)=>{const hd=Buffer.alloc(8);hd.writeUInt32LE(bytes.length+pad(bytes.length));hd.writeUInt32LE(code,4);return Buffer.concat([hd,bytes,Buffer.alloc(pad(bytes.length),padding)])};
const jsonChunk=chunk(text,0x4e4f534a,0x20),binChunk=chunk(data,0x004e4942,0);
header.writeUInt32LE(0x46546c67);header.writeUInt32LE(2,4);header.writeUInt32LE(12+jsonChunk.length+binChunk.length,8);
const glb=Buffer.concat([header,jsonChunk,binChunk]);
const name=path.join(__dirname,'B2-Voxel.glb');
fs.writeFileSync(name+'.tmp',glb);
const report=require('./validate-voxel.js')(fs.readFileSync(name+'.tmp'),T,frames,objects,ids,rig);
assert.equal(hash(script),out.asset.extras.modelSHA256,'Model changed during export');
fs.renameSync(name+'.tmp',name);
console.log(JSON.stringify({file:path.basename(name),bytes:glb.length,modelSHA256:hash(script),glbSHA256:hash(name),...report,triangles},null,2));
