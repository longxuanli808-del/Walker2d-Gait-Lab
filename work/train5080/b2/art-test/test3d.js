global.window={};const T=require('../three/three.min.js');require('../player/model3d.js');
const frames=require('../../../../outputs/Train5080/B2/player/data/clip-2000000.json').frames;
let model=window.makeB2Model(T);let box=new T.Box3(),sum=0,n=0;
model.root.traverse(o=>{if(o.isMesh){n++;sum+=o.geometry.index.count/3}});
console.log(n,sum);for(const p of frames){model.update(p);model.root.updateMatrixWorld(true);box.expandByObject(model.root,true);if(!p.sample)console.log(box)}console.log(box);
