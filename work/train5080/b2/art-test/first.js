/* B2, a dimensional costume over the planar Walker2d trajectory.
 * +X forward, Y up. Only the visual rig has depth. No physics inputs are altered.
 */
window.makeB2Model=function(T){
  'use strict';
  const root=new T.Group();
  root.name='B2 · 2D motion';
  const pi=Math.PI, tau=2*pi, V=T.Vector3;
  const power=(q,p)=>Math.sign(q)*Math.pow(Math.abs(q),p);
  const limit=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
  const mat=(color,roughness=.76)=>new T.MeshStandardMaterial({color,roughness,metalness:0});
  const orange=mat(0xff6108), trim=mat(0xff761a), rib=mat(0xf55a09), warm=mat(0xd74605), seam=mat(0xb03706);
  const skin=mat(0xffbd90), blush=mat(0xff7950), navy=mat(0x162d54), cuff=mat(0x1d355f);
  const hair=mat(0x302123,.67), fringe=mat(0x372629,.66), brow=mat(0x2a1b1c), eye=mat(0x24171b,.44);
  const white=mat(0xfff7ea), shoe=mat(0xffeedc), outsole=mat(0xff6a11), tongue=mat(0xf1d9c1);
  const glint=new T.MeshBasicMaterial({color:0xfffbf1});
  const group=(parent,x=0,y=0,z=0)=>{
    const g=new T.Group();g.position.set(x,y,z);parent.add(g);return g;
  };
  function mesh(g,geo,m,x=0,y=0,z=0){
    const o=new T.Mesh(geo,m);o.position.set(x,y,z);
    o.castShadow=o.receiveShadow=true;g.add(o);return o;
  }
  const sphere=new T.SphereGeometry(1,28,18);
  function ball(g,m,x,y,z,rx,ry,rz){
    const o=mesh(g,sphere,m,x,y,z);o.scale.set(rx,ry,rz);return o;
  }
  // Seam-free ring lofts. v goes from the base to the tip. n-sided rings.
  function lathe(g,m,vCount,fn,n=36){
    const vertices=[],tri=[];
    for(let v=0;v<vCount;v++)for(let i=0;i<n;i++){
      vertices.push(...fn(v,i*tau/n));
      if(v+1<vCount){
        const a=v*n+i,b=v*n+(i+1)%n;
        tri.push(a,a+n,b,b,a+n,b+n);
      }
    }
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3));
    geo.setIndex(tri);geo.computeVertexNormals();return mesh(g,geo,m);
  }
  function rings(g,m,rows,p=1,n=36){
    return lathe(g,m,rows.length,(v,a)=>{
      const [y,rx,rz=rx,x=0,z=0]=rows[v];
      return [x+rx*power(Math.cos(a),p),y,z+rz*power(Math.sin(a),p)];
    },n)
  }
  // Smooth closed shapes from a handful of profiles, for broad curved locks.
  function soft(g,m,rows,p=1){
    const spline=i=>new T.CatmullRomCurve3(rows.map(q=>new V(q[i],q[i+1]||0,q[i+2]||0)),false,'catmullrom',.45);
    const xy=spline(0),off=spline(3),arr=[];
    for(let i=0;i<=24;i++){
      const a=xy.getPoint(i/24),b=off.getPoint(i/24);
      arr.push([a.x,Math.max(0,a.y),Math.max(0,a.z),b.x,b.y]);
    }
    return rings(g,m,arr,p,28)
  }
  function line(g,m,points,r,cap=true){
    const pts=points.map(q=>new V(...q));
    mesh(g,new T.TubeGeometry(new T.CatmullRomCurve3(pts),16,r,10,false),m);
    if(cap)for(const p of [pts[0],pts[pts.length-1]])ball(g,m,p.x,p.y,p.z,r,r,r);
  }
  const spine=group(root);
  // Soft flared pullover and pouch. The fabric is rigid by design.
  rings(spine,orange,[
    [-.042,0,0],[-.042,.252,.338],[-.036,.277,.356],[-.016,.284,.366],
    [.025,.287,.365],[.19,.277,.347],[.38,.258,.326],[.457,.239,.307],
    [.514,.204,.276],[.556,.157,.214],[.576,.08,.12],[.58,0,0]
  ],.88);
  rings(spine,rib,[[-.039,.265,.339],[-.037,.278,.352],[-.021,.284,.364],[-.013,.285,.365]],.88);
  rings(spine,trim,[[.034,0,0,.246],[.034,.041,.169,.238],[.043,.067,.203,.232],
    [.062,.075,.211,.229],[.099,.075,.207,.227],[.216,.065,.146,.232],[.238,.058,.138,.231],
    [.247,.036,.125,.231],[.25,0,0,.231]],.72);
  ball(spine,skin,.035,.597,0,.133,.161,.14);
  // The padded hood is a single orange shell with a curled lip. Arc facing +X.
  const cranium=group(spine,-.025,1.142,0);
  const hood=[
    [-.575,0,0],[-.568,.089,.096],[-.547,.173,.185],[-.51,.252,.273],[-.45,.34,.368],
    [-.357,.43,.479],[-.25,.492,.545],[-.14,.535,.593],[-.025,.556,.618],
    [.094,.554,.619],[.194,.533,.603],[.28,.503,.574],[.34,.468,.541],
    [.389,.432,.506],[.406,.408,.478],[.408,.392,.467],[.403,.377,.457],
    [.382,.359,.445],[.355,.345,.435],[.32,.328,.413],[.29,.294,.38],[.23,.25,.35],[.15,0,0]
  ];
  function shell(start,finish,material){
    return lathe(cranium,material,finish-start+1,(i,a)=>{
      const [x,ry,rz]=hood[start+i],s=Math.sin(a),c=Math.cos(a);
      const bottom=Math.pow(Math.max(0,-s),7),fall=bottom*ry;
      return [x-.24*fall,ry*power(s,.94)-.195*fall,rz*power(c,.94)];
    },64);
  }
  shell(0,13,orange);shell(13,17,trim);shell(17,20,warm);shell(20,22,seam);
  // Hood-to-collar taper at the back of the neck.
  rings(spine,orange,[[.468,0,0,-.081],[.49,.153,.241,-.075],[.556,.237,.278,-.08],
    [.638,.317,.338,-.087],[.744,.377,.425,-.084],[.778,.317,.365,-.081],[.82,0,0,-.08]],.88);
  for(const s of [-1,1]){
    line(spine,orange,[[.236,.48,0],[.247,.529,s*.096],[.258,.582,s*.195],[.278,.671,s*.295],[.295,.76,s*.34]],.044);
  }
  // Squircle face. Draw eyes, brows and blush against its analytical surface.
  const fx=.279,fy=-.045,ax=.312,ay=.389,az=.464,exp=2.36;
  const surface=(y,z)=>fx+ax*Math.pow(Math.max(.001,1-Math.pow(Math.abs((y-fy)/ay),exp)-Math.pow(Math.abs(z/az),exp)),1/exp);
  lathe(cranium,skin,37,(i,a)=>{
    const b=(i/36-.5)*pi,r=power(Math.cos(b),2/exp);
    return [fx+ax*power(Math.sin(b),2/exp),fy+ay*r*power(Math.sin(a),2/exp),az*r*power(Math.cos(a),2/exp)];
  },64);
  function onFace(m,y,z,thick,h,w,lift=0){
    const x=surface(y,z),e=.001;
    const normal=new V(1,(x-surface(y+e,z))/e,(x-surface(y,z+e))/e).normalize();
    const o=ball(cranium,m,x+lift,y,z,thick,h,w);
    o.quaternion.setFromUnitVectors(new V(1,0,0),normal);
    return o
  }
  for(const s of [-1,1]){
    const z=.198*s;
    onFace(eye,-.104,z,.026,.084,.055,.005);
    const dot=onFace(glint,-.068,z+.014,.009,.018,.014,.026);dot.castShadow=false;
    const browLine=[[-.043,.14],[-.018,.128],[.012,.104],[.017,.077]];
    const curve=[[.062,.128],[.085,.164],[.092,.202],[.078,.242],[.058,.259]];
    line(cranium,brow,curve.map(([v,r])=>[surface(v,r)+.004,v,r*s]),.016);
    for(const y of [.259,.309]){
      const j=onFace(blush,-.216,s*y,.009,.035,.018,.003);j.rotateX(-.38)
    }
  }
  line(cranium,brow,[-.067,-.047,-.023,0,.023,.047,.067].map(z=>{
    const y=-.272+6*z*z;return [surface(y,z)+.006,y,z]
  }),.009);
  // Swept fringe, simplified into large sculpted pieces.
  for(const s of [-1,1]){
    ball(cranium,hair,.344,.064,s*.389,.093,.213,.082);
    soft(cranium,hair,[
      [-.077,0,0,.437,s*.354],[-.039,.055,.081,.462,s*.363],[.045,.086,.103,.461,s*.371],
      [.166,.114,.13,.453,s*.316],[.254,.112,.138,.441,s*.22],[.321,.076,.102,.41,s*.148],
      [.354,0,0,.408,s*.105]
    ]);
  }
  soft(cranium,fringe,[
    [.0,0,0,.625,-.14],[.022,.057,.088,.619,-.08],[.079,.086,.136,.591,-.014],
    [.171,.108,.165,.558,.057],[.27,.12,.174,.514,.031],[.343,.089,.125,.466,.008],[.391,0,0,.407,.006]
  ]);
  soft(cranium,hair,[
    [.029,0,0,.521,.27],[.052,.056,.099,.516,.252],[.153,.102,.131,.498,.245],
    [.252,.11,.122,.471,.182],[.336,.081,.116,.429,.114],[.368,0,0,.397,.092]
  ]);
  soft(cranium,hair,[
    [.039,0,0,.503,-.395],[.059,.059,.086,.501,-.347],[.146,.107,.139,.503,-.278],
    [.234,.127,.146,.492,-.19],[.318,.091,.132,.439,-.13],[.371,0,0,.395,-.076]
  ]);
  const arms=[],legs=[];
  for(const s of [1,-1]){
    const sleeve=group(spine,0,.43,.282*s);
    const arm=group(sleeve);arm.rotation.x=-.284*s;
    // A single curved puffy sleeve and its cuff.
    rings(arm,orange,[
      [-.479,0,0,.045],[-.475,.114,.111,.045],[-.453,.136,.131,.038],[-.421,.14,.137,.03],
      [-.255,.134,.136,.002],[-.15,.137,.14,-.009],[-.034,.131,.133,-.002],
      [.03,.117,.116,0],[.079,.084,.087,.004],[.108,0,0,.004]
    ]);
    const palm=group(arm,.044,-.472);palm.rotation.z=.235;
    rings(palm,rib,[[-.078,0],[-.074,.099],[-.065,.113],[-.018,.118],[.002,.116],[.008,.09],[.009,0]]);
    ball(palm,skin,0,-.141,0,.103,.117,.101);
    ball(palm,skin,.078,-.126,-s*.043,.049,.064,.049);
    arms.push(sleeve);
    const thigh=group(root),shin=group(root),foot=group(root);
    rings(thigh,navy,[
      [-.585,0],[-.577,.054],[-.55,.097],[-.505,.127],[-.45,.141],[-.396,.143],[-.21,.153],[-.071,.154],
      [.042,.144],[.105,.11],[.139,0]
    ]);
    rings(shin,navy,[
      [-.355,0],[-.351,.094],[-.336,.124],[-.303,.136],[-.263,.137],[-.124,.139],
      [-.012,.142],[.053,.128],[.106,.09],[.135,0]
    ]);
    rings(shin,cuff,[[-.416,0],[-.414,.089],[-.408,.112],[-.395,.118],[-.344,.119],[-.332,.11],[-.328,0]]);
    ball(shin,tongue,0,-.443,0,.089,.086,.092);
    // Heel center at y=0, ground-contact line at -.06, toe center at +.20 m.
    rings(foot,outsole,[
      [-.06,0,0,.098],[-.06,.11,.094,.098],[-.058,.125,.115,.098],[-.048,.145,.128,.098],
      [-.035,.158,.13,.098],[-.016,.162,.131,.098],[-.006,.163,.13,.098],[-.002,0,0,.098]
    ],.72);
    rings(foot,shoe,[
      [-.012,0,0,.098],[-.009,.159,.128,.098],[.001,.165,.132,.098],[.026,.166,.131,.096],
      [.057,.165,.128,.091],[.079,.157,.126,.08],[.094,.127,.118,.05],[.117,.105,.112,.025],
      [.145,.094,.104,.009],[.156,.081,.084,.007],[.161,0,0,.006]
    ],.81);
    const strap=ball(foot,white,.125,.098,0,.046,.031,.105);strap.rotation.z=-.27;
    legs.push({thigh,shin,foot,z:.157*s});
  }
  function update(pose){
    const {hip,shoulder,legs:coords}=pose;
    const cam=Number.isFinite(pose.camera)?pose.camera:hip[0];
    const angle=Math.atan2(hip[0]-shoulder[0],shoulder[1]-hip[1]);
    spine.position.set(hip[0]-cam,hip[1],0);spine.rotation.z=angle;
    const strides=[];
    legs.forEach(({thigh,shin,foot,z},i)=>{
      const [k,a,h,toe]=coords[i];
      thigh.position.set(hip[0]-cam,hip[1],z);
      thigh.rotation.z=Math.atan2(k[0]-hip[0],hip[1]-k[1]);
      shin.position.set(k[0]-cam,k[1],z);
      shin.rotation.z=Math.atan2(a[0]-k[0],k[1]-a[1]);
      foot.position.set(h[0]-cam,h[1],z);
      foot.rotation.z=Math.atan2(toe[1]-h[1],toe[0]-h[0]);
      strides.push(Math.atan2(k[0]+a[0]-2*hip[0],2*hip[1]-k[1]-a[1]));
    });
    const counter=limit(.54*(strides[0]-strides[1]),-.86,.86);
    arms[0].rotation.z=-counter-.05;arms[1].rotation.z=counter-.05;
  }
  return {root,update}
};
