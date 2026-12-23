// Coordinate system: +Y up, +Z forward, lengths in meters.
// The angles are authored fitting poses. No simulation data are used.
function buildB2(T) {
 const root=new T.Group(),joints={},shapes=new Map(),materials={};
 root.name='B2 | Campus';
 const colors={Hood:0xff5f05,Binding:0xff761e,Shadow:0xd94007,Seams:0xed5008,Chest:0xff630d,Pocket:0xeb4e09,
 Cuff:0xd64406, Hem:0xe04806,Peach:0xffbf8f,Blush:0xff8159,Hair:0x381f1b,Fringe:0x48251c, Cocoa:0x2b1917,
 Eyes:0x23191d,Smile:0x44211c,Cream:0xfff4dc,Shell:0xffefcf, Highlights:0xfffbf3, Sand:0xebceab,
 Navy:0x13294b, Denim:0x1b3459,Blue:0x2b4568, Ink:0x0c203d, Rubber:0xfa570a};
 function group(parent,name,x=0,y=0,z=0){
   let o=new T.Group();o.name=name;o.position.set(x,y,z);parent.add(o);joints[name]=o;return o
 }
 function surface(w,h,d,r) {
   const key=[w,h,d,r].join();
   if(shapes.has(key))return shapes.get(key);
   r=Math.min(r,w*.48,h*.48,d*.48);
   const g=new T.BufferGeometry(),p=[],n=[],idx=[],b=[w/2,h/2,d/2],inn=b.map(x=>x-r);
   const axes=b.map((v,i)=>{const cuts=r>.01?4:r>.003?3:2;
      const q=Array.from({length:cuts+1},(_,j)=>inn[i]+r*j/cuts);
      return q.map(x=>-x).reverse().concat(q)});
   for(let i=0;i<3;i++)for(const s of [-1,1]){
     const j=(i+1)%3,k=(i+2)%3,base=p.length/3,m=axes[j].length;
     for(let y=0;y<axes[k].length;y++)for(let x=0;x<m;x++){
       let v=[0,0,0];v[i]=s*b[i];v[j]=axes[j][x];v[k]=axes[k][y];
       let c=v.map((a,l)=>Math.min(Math.max(a,-inn[l]),inn[l])),d=v.map((a,l)=>a-c[l]),l=Math.hypot(...d);
       for(let t=0;t<3;t++){p.push(c[t]+r*d[t]/l);n.push(d[t]/l)}
       if(x&&y){let a=base+y*m+x;if(s>0)idx.push(a-m-1,a-m,a,a-m-1,a,a-1);else idx.push(a-m-1,a,a-m,a-m-1,a-1,a)}
     }
   }
   g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('normal',new T.Float32BufferAttribute(n,3));g.setIndex(idx);
   shapes.set(key,g);return g
 }
 function box(parent,name,mat,x,y,z,w,h,d,r=.004){
   if(colors[mat]===undefined)throw Error(mat);
   const m=materials[mat]||=new T.MeshStandardMaterial({name:mat,color:colors[mat],roughness:mat==='Eyes'?.29:.8});
   let obj=new T.Mesh(surface(w,h,d,r),m);obj.name=name;obj.position.set(x,y,z);obj.castShadow=true;obj.receiveShadow=true;
   parent.add(obj);return obj;
 }
 const pelvis=group(root,'Hips'),body=group(pelvis,'Spine',0,.025),chest=group(body,'Chest',0,.145);
 box(pelvis,'Seat','Navy',0,.009,-.001,.326,.088,.207,.016);
 box(body,'Jersey waist','Hem',0,-.004,0,.34,.052,.218,.009);
 box(chest,'Hoodie','Chest',0,.046,0,.353,.357,.234,.017);
 box(body,'Waist rib','Seams',0,.005,.001,.35,.039,.228,.007);
 box(chest,'Kangaroo pocket','Pocket',0,-.066,.119,.247,.075,.015,.006);
 box(chest,'Pocket inset','Pocket',0,-.024,.119,.201,.029,.014,.004);
 box(chest,'Pocket band','Pocket',0,-.006,.119,.158,.024,.014,.003);
 box(chest,'Pocket rim','Binding',0,.005,.124,.153,.006,.007,.002);
 box(chest,'Collar','Shadow',0,.208,.003,.251,.048,.207,.012);
 const head=group(chest,'Head',0,.239,.003);
 box(head,'Square hood','Hood',0,.247,-.007,.507,.503,.464,.021);
 box(head,'Hood rear panel','Hood',0,.242,-.233,.482,.474,.031,.014);
 box(head,'Back seam','Seams',0,.242,-.249,.006,.445,.003,.001);
 box(head,'Lining','Shadow',0,.243,.222,.452,.446,.022,.012);
 box(head,'Face','Peach',0,.241,.231,.415,.405,.028,.011);
 // Recessed hood opening.
 for(const side of [-1,1]){
   box(head,'Hood welt '+side,'Hood',side*.229,.247,.222,.048,.48,.064,.011);
   box(head,'Temple '+side,'Cocoa',side*.2,.33,.242,.018,.179,.018,.004)
 }
 box(head,'Hood brow','Hood',0,.471,.222,.497,.051,.064,.012);
 box(head,'Hood neckline','Hood',0,.02,.222,.497,.047,.064,.011);
 box(head,'Fringe base','Hair',0,.385,.244,.412,.127,.022,.005);
 const locks=[[-.206,-.157,.222],[-.157,-.092,.263],[-.092,-.042,.291],[-.042,.037,.263],[.037,.104,.312],[.104,.151,.354],[.151,.207,.263]];
 locks.forEach(([x,y,z],i)=>box(head,'Bangs '+i,i%3===1?'Fringe':'Hair',(x+y)/2,(.439+z)/2,.248+(i%2)*.002,
    y-x+.002,.439-z,.019,.0034));
 for(const side of [-1,1]){
   box(head,'Eye '+side,'Eyes',side*.099,.204,.246,.048,.103,.012,.004);
   box(head,'Glint '+side,'Highlights',side*.099+.009,.235,.253,.021,.023,.004,.001);
   box(head,'Cheek '+side,'Blush',side*.178,.133,.245,.051,.034,.005,.002);
   box(head,'Smile corner '+side,'Smile',side*.042,.109,.247,.02,.031,.007,.002);
 }
 box(head,'Smile','Smile',0,.092,.247,.101,.02,.007,.002);
 for(const [sign,s] of [[1,'L'],[-1,'R']]){
   box(chest,'Eyelet.'+s,'Shadow',sign*.065,.167,.117,.028,.024,.012,.006);
   let cordH=sign===1?.085:.07
   box(chest,'Drawcord.'+s,'Cream',sign*.065,.168-cordH/2,.127,.013,cordH,.013,.003);
   box(chest,'Cord tip.'+s,'Sand',sign*.065,.168-cordH,.127,.017,.021,.017,.003);
   const a=group(chest,'UpperArm.'+s,sign*.255,.155,0);
   box(a,'Upper sleeve.'+s,'Hood',0,-.051,0,.148,.232,.183,.014);
   const e=group(a,'Forearm.'+s,0,-.165,0);
   box(e,'Elbow.'+s,'Seams',0,-.002,0,.14,.086,.16,.035);
   box(e,'Sleeve.'+s,'Hood',0,-.078,0,.147,.153,.182,.012);
   box(e,'Cuff.'+s,'Cuff',0,-.17,0,.14,.044,.168,.006);
   const hand=group(e,'Hand.'+s,0,-.191,.002);
   box(hand,'Palm.'+s,'Peach',0,-.032,0,.129,.081,.147,.012);
   const hip=group(pelvis,'Thigh.'+s,sign*.093,0,0);
   box(hip,'Trouser.'+s,'Navy',0,-.096,0,.169,.239,.198,.013);
   box(hip,'Side pocket.'+s,'Denim',sign*.084,-.099,-.012,.014,.11,.12,.006);
   box(hip,'Pocket cover.'+s,'Blue',sign*.09,-.063,-.012,.008,.033,.126,.003);
   const knee=group(hip,'Shin.'+s,0,-.212,0);
   box(knee,'Knee.'+s,'Navy',0,-.007,0,.157,.101,.183,.038);
   box(knee,'Pant leg.'+s,'Navy',0,-.079,0,.166,.159,.195,.013);
   box(knee,'Ankle cuff.'+s,'Denim',0,-.146,0,.17,.044,.2,.007);
   const foot=group(knee,'Foot.'+s,0,-.183,.003);
   box(foot,'Trainer.'+s,'Shell',0,-.012,.025,.169,.086,.23,.014);
   box(foot,'Heel guard.'+s,'Sand',0,-.023,-.084,.165,.055,.024,.01);
   box(foot,'Pull tab.'+s,'Rubber',0,.007,-.096,.052,.05,.012,.004);
   box(foot,'Midsole.'+s,'Cream',0,-.051,.025,.175,.028,.237,.008);
   box(foot,'Outsole.'+s,'Rubber',0,-.075,.025,.175,.03,.239,.008);
   for(let i=0;i<2;i++)box(foot,'Lace '+i+'.'+s,'Highlights',0,.031,.085+i*.027,.111,.011,.015,.004);
   for(let i=0;i<2;i++) box(foot,'Shoe trim '+i+'.'+s,i===0?'Rubber':'Sand',sign*.084,-.008,-.037+i*.025,.006,.037,.014,.001).rotation.x=.35;
 }
 const deg=Math.PI/180;
 function pose(id){
   for(const g of Object.values(joints))g.rotation.set(0,0,0);
   const rot=(name,x=0,y=0,z=0)=>joints[name].rotation.set(x*deg,y*deg,z*deg,'YXZ');
   pelvis.position.set(0,0,0);
   if(id==='stride'){
      rot('Hips',0,4,0);rot('Spine',2,-7);rot('Chest',0,-3);rot('Head',-2,7,-2);
      rot('Thigh.R',-29);rot('Shin.R',15);rot('Foot.R',2,-3);
      rot('Thigh.L',12);rot('Shin.L',41);rot('Foot.L',-27,4);
      rot('UpperArm.L',-19,0,6);rot('Forearm.L',-22);
      rot('UpperArm.R',31,0,-5);rot('Forearm.R',-12);
   }else if(id==='hello'){
      rot('Chest',0,2,0);rot('Head',-3,1,5);
      rot('UpperArm.L',-9,-5,61);rot('Forearm.L',-8,-10,88);
      rot('UpperArm.R',3,0,-6);rot('Forearm.R',-8);
      rot('Thigh.L',0,5,6);rot('Foot.L',0,5,-6);rot('Foot.R',0,-4);
   }else{
      for(const [sg,s] of [[1,'L'],[-1,'R']]){
        rot('Foot.'+s,0,5*sg);rot('UpperArm.'+s,2,0,3*sg);rot('Forearm.'+s,-5);
      }
   }
   root.updateMatrixWorld(true);
   let minY=Infinity;
   for(const side of ['L','R']){
     const sole=joints['Foot.'+side].getObjectByName('Outsole.'+side), pos=sole.geometry.attributes.position;
     for(let i=0;i<pos.count;i++)minY=Math.min(minY,new T.Vector3().fromBufferAttribute(pos,i).applyMatrix4(sole.matrixWorld).y)
   }
   pelvis.position.y=-minY;root.updateMatrixWorld(true);
 }
 pose('stand');
 return {root,joints,pose};
}
if(typeof module!=='undefined' && module.exports)module.exports=buildB2;
