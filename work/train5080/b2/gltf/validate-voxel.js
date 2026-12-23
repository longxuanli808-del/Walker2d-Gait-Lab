'use strict';
const assert=require('node:assert/strict');
module.exports=function(file,T,frames,objects,ids,rig){
 const read=i=>file.readUInt32LE(i);
 assert(read(0)===0x46546c67&&read(4)===2&&read(8)===file.length);
 assert(read(16)===0x4e4f534a&&read(12)%4===0);
 const start=20+read(12),bin=start+8;
 const gltf=JSON.parse(file.subarray(20,start).toString('utf8'));
 assert(gltf.asset.version==='2.0'&&read(start+4)===0x004e4942&&read(start)===file.length-bin);
 assert(gltf.buffers.length===1&&gltf.buffers[0].byteLength===read(start));
 let cursor=0;
 for(const v of gltf.bufferViews){
  assert(v.buffer===0&&v.byteOffset%4===0&&v.byteOffset>=cursor&&v.byteLength>0);
  assert(v.byteOffset+v.byteLength<=read(start));cursor=v.byteOffset+v.byteLength;
 }
 const data=gltf.accessors.map(a=>{
  const view=gltf.bufferViews[a.bufferView];
  const w={SCALAR:1,VEC3:3,VEC4:4}[a.type],C={5126:Float32Array,5123:Uint16Array,5125:Uint32Array}[a.componentType];
  assert(a.count>0&&view.byteLength===a.count*w*C.BYTES_PER_ELEMENT);
  const values=new C(file.buffer,file.byteOffset+bin+view.byteOffset,a.count*w);
  assert(values.every(Number.isFinite));
  if(a.min){
   for(let j=0;j<w;j++){
    let lo=Infinity,hi=-Infinity;
    for(let k=j;k<values.length;k+=w){lo=Math.min(values[k],lo);hi=Math.max(values[k],hi)}
    assert(a.min[j]===lo&&a.max[j]===hi);
   }
  }
  return values;
 });
 assert.equal(gltf.nodes.length,objects.length);
 let instances=0;
 const copy=gltf.nodes.map((n,id)=>{
   const src=objects[id],o=new T.Object3D();
   o.position.fromArray(n.translation);o.quaternion.fromArray(n.rotation);o.scale.fromArray(n.scale);
   assert(Math.abs(o.quaternion.length()-1)<1e-5);
   assert.deepEqual(n.children||[],src.children.map(c=>ids.get(c)));
   if(src.isMesh){
    instances++;
    const prim=gltf.meshes[n.mesh].primitives[0],p=data[prim.attributes.POSITION],normal=data[prim.attributes.NORMAL],idx=data[prim.indices];
    assert.deepEqual(gltf.materials[prim.material].pbrMetallicRoughness.baseColorFactor,[...src.material.color.toArray(),src.material.opacity]);
    const material=gltf.materials[prim.material];
    assert.equal(material.pbrMetallicRoughness.roughnessFactor,src.material.roughness??1);
    assert.equal(material.pbrMetallicRoughness.metallicFactor,src.material.metalness??0);
    const col=src.geometry.getAttribute('color');
    if(col){
      const rgba=data[prim.attributes.COLOR_0];
      assert.equal(rgba.length,col.count*col.itemSize);
      for(let i=0;i<col.count;i++){
        const offset=i*col.itemSize;
        for(let j=0;j<col.itemSize;j++){
          const actual=[col.getX(i),col.getY(i),col.getZ(i),col.itemSize===4?col.getW(i):1][j];
          assert(Math.abs(actual-rgba[offset+j])<1e-7);
        }
      }
    }
    assert.equal(p.length,normal.length);assert(idx.length>0&&idx.length%3===0&&idx.every(i=>i<p.length/3));
    assert(p.every((x,i)=>x===src.geometry.attributes.position.array[i]));
    assert(normal.every((x,i)=>x===src.geometry.attributes.normal.array[i]));
    for(let j=0;j<normal.length;j+=3)assert(Math.abs(Math.hypot(normal[j],normal[j+1],normal[j+2])-1)<1e-4);
    const source=src.geometry.index?.array;
    if(source){
     let original=0;
     for(let i=0;i<idx.length;i+=3){
      while(original<source.length&&!(idx[i]===source[original]&&idx[i+1]===source[original+1]&&idx[i+2]===source[original+2]))original+=3;
      assert(original<source.length);original+=3;
     }
    }
   }else assert(n.mesh===undefined);
   return o;
 });
 gltf.nodes.forEach((n,id)=>(n.children||[]).forEach(k=>copy[id].add(copy[k])));
 const anim=gltf.animations[0],targets=new Set();
 let maxError=0;
 function checkPose(k){
  rig.update(frames[k]);rig.root.updateMatrixWorld(true);copy[0].updateMatrixWorld(true);
  for(let i=0;i<copy.length;i++){
   const a=copy[i].matrixWorld.elements,b=objects[i].matrixWorld.elements;
   for(let j=0;j<16;j++)maxError=Math.max(maxError,Math.abs(a[j]-b[j]));
  }
 }
 checkPose(0);
 const channels=anim.channels.map(ch=>{
  const t=ch.target,s=anim.samplers[ch.sampler],times=data[s.input],values=data[s.output];
  assert(!targets.has(t.node+t.path));targets.add(t.node+t.path);
  const width=t.path==='rotation'?4:3,prop={translation:'position',rotation:'quaternion',scale:'scale'}[t.path];
  assert(values.length===frames.length*width&&times.length===frames.length&&s.interpolation==='LINEAR');
  times.forEach((time,k)=>assert(Math.abs(time-k/gltf.asset.extras.framesPerSecond)<1e-5&&(!k||time>times[k-1])));
  return k=>{
   const dest=copy[t.node][prop];dest.fromArray(values,k*width);
   if(width===4)assert(Math.abs(dest.length()-1)<1e-5);
  };
 });
 for(let k=0;k<frames.length;k++){channels.forEach(set=>set(k));checkPose(k)}
 assert(maxError<1e-5);
 return {nodes:copy.length,meshInstances:instances,uniqueMeshes:gltf.meshes.length,materials:gltf.materials.length,
    channels:channels.length,frames:frames.length,durationSeconds:(frames.length-1)/gltf.asset.extras.framesPerSecond,maxWorldTransformError:maxError};
};
