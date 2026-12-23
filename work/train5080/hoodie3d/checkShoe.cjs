const T=require('../b2/three/three.min.js'),m=require('./model.js')(T);
for(let id of ['stand','stride','hello']){
m.pose(id);
for(let s of ['R','L']){
 const sole=m.joints['Foot.'+s].getObjectByName('Outsole.'+s);
 const ext=o=>new T.Box3().setFromObject(o,true);
 console.log(id,s,ext(sole).min.toArray().map(x=>x.toFixed(4)),ext(sole).max.toArray().map(x=>x.toFixed(4)),ext(m.joints['UpperArm.'+s].getObjectByName('Upper sleeve.'+s)).max.y.toFixed(4),ext(m.joints.Head).min.y.toFixed(4));
}
}
