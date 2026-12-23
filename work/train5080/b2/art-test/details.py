from pathlib import Path
src=Path("art-test/pre-details.js").read_text()
src=src.replace("skin=mat(0xffbd90)","skin=mat(0xffbd90,.57)").replace("hair=mat(0x302123,.67), fringe=mat(0x372629,.66)","hair=mat(0x302123,.50), fringe=mat(0x372629,.47)").replace("eye=mat(0x24171b,.44)","eye=mat(0x24171b,.32)")
src=src.replace("  const group=",r"""  const thread=mat(0xffa154,.8), edge=mat(0xe95207,.82), navyThread=mat(0x2e466e,.82);
  const rubber=mat(0xd74c07,.76), welt=mat(0xfff9ed,.65);
  // Object-space knit breakup. Linear mipmaps suppress shimmer on the moving silhouette.
  const weave=new Uint8Array(256*256*4);
  let seed=0x1bb27;
  for(let i=0;i<weave.length;i+=4){
    for(let j=0;j<3;j++){
      seed=(Math.imul(1664525,seed)+1013904223)>>>0;
      weave[i+j]=seed>>>24;
    }
    weave[i+3]=255;
  }
  const grain=new T.DataTexture(weave,256,256,T.RGBAFormat);
  grain.wrapS=grain.wrapT=T.RepeatWrapping;
  grain.generateMipmaps=true;grain.minFilter=T.LinearMipmapLinearFilter;
  grain.magFilter=T.LinearFilter;grain.needsUpdate=true;
  function clothProgram(shader){
    shader.uniforms.b2FiberMap={value:grain};
    shader.vertexShader='varying vec3 b2Local;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>','#include <begin_vertex>\n b2Local = position;');
    shader.fragmentShader='varying vec3 b2Local;\nuniform sampler2D b2FiberMap;\n'+shader.fragmentShader.replace(
      '#include <normal_fragment_maps>',`#include <normal_fragment_maps>
      vec3 b2Grain = texture2D(b2FiberMap,0.62*(b2Local.xy + b2Local.z*vec2(0.73,-0.39))).rgb;
      b2Grain += texture2D(b2FiberMap,0.74*(b2Local.zy + b2Local.x*vec2(-0.46,0.75))).rgb;
      b2Grain -= vec3(1.0);
      diffuseColor.rgb *= 1.0 + 0.10*b2Grain.r;
      roughnessFactor = clamp(roughnessFactor + 0.066*b2Grain.g, 0.25, 1.0);
      normal = normalize(normal + 0.058*b2Grain);
      `);
  }
  for(const fabric of [orange,trim,warm,rib,navy,cuff]){
    fabric.onBeforeCompile=clothProgram;
    fabric.customProgramCacheKey=()=>'B2-knit-v1';
  }
  orange.addEventListener('dispose',()=>grain.dispose());
  const group=""")
src=src.replace("  const spine=group(root);",r"""  // Compact stitch batches with an independent raised thread per dash.
  function sewing(g,m,r,paths,pitch=.019){
    const positions=[],triangles=[],dir=new V(),u=new V(),v=new V(),pick=new V();
    const a=new V(),b=new V(),k=5;
    for(const points of paths){
      const path=new T.CatmullRomCurve3(points.map(p=>new V(...p)));
      const n=Math.max(2,Math.round(path.getLength()/pitch));
      for(let i=0;i<n;i++){
        path.getPointAt((i+.12)/n,a);path.getPointAt((i+.82)/n,b);
        dir.subVectors(b,a).normalize();pick.set(0,Math.abs(dir.y)<.91?1:0,Math.abs(dir.y)<.91?0:1);
        u.crossVectors(dir,pick).normalize();v.crossVectors(dir,u);
        const start=positions.length/3;
        for(let j=0;j<k;j++){
          const co=r*Math.cos(j*tau/k),si=r*Math.sin(j*tau/k);
          const x=u.x*co+v.x*si,y=u.y*co+v.y*si,z=u.z*co+v.z*si;
          positions.push(a.x+x,a.y+y,a.z+z,b.x+x,b.y+y,b.z+z);
          const q=start+2*j,w=start+2*((j+1)%k);
          triangles.push(q,w,q+1,w,w+1,q+1);
        }
      }
    }
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));
    geo.setIndex(triangles);geo.computeVertexNormals();
    mesh(g,geo,m).castShadow=false;
  }
  function knit(g,m,profile,count,powerExp=1){
    lathe(g,m,profile.length,(v,a)=>{
      const [y,rx,rz=rx]=profile[v],ribbing=1+.010*Math.cos(count*a);
      return [rx*power(Math.cos(a),powerExp)*ribbing,y,rz*power(Math.sin(a),powerExp)*ribbing];
    },4*count);
  }
  function contour(rx,rz,y,p=1,x=0,n=44){
    return Array.from({length:n+1},(_,j)=>[x+rx*power(Math.cos(j*tau/n),p),y,rz*power(Math.sin(j*tau/n),p)]);
  }
  const spine=group(root);""")
src=src.replace("  rings(spine,rib,[[-.039,.265,.339],[-.037,.278,.352],[-.021,.284,.364],[-.013,.285,.365]],.88);", """  knit(spine,rib,[[-.044,.261,.341],[-.043,.28,.357],[-.036,.287,.37],[-.011,.29,.371],[.013,.292,.371],[.02,.287,.366]],80,.88);
  sewing(spine,thread,.0022,[contour(.29,.368,.027,.88)],.024);""")
src=src.replace("  rings(spine,skin,", """  // Twin topstitching on the pouch and its sloped hand openings.
  const stitchLines=[];
  for(const side of [-1,1]){
    for(const inset of [.021,.033]){
      stitchLines.push(Array.from({length:9},(_,i)=>{
        const t=i/8,y=.095+.121*t,rz=.207-.061*t,z=rz-inset;
        return [.229+.005*t+(.075-.01*t)*Math.pow(1-Math.pow(z/rz,2/.72),.36),y,z*side];
      }));
    }
  }
  for(const [y,x,rx,rz] of [[.061,.229,.075,.211],[.073,.229,.075,.21],[.223,.232,.063,.144]]){
    stitchLines.push(Array.from({length:17},(_,i)=>{
      const z=(i-8)*.095*rz;
      return [x+.002+rx*Math.pow(1-Math.pow(Math.abs(z)/rz,2/.72),.36),y,z];
    }));
  }
  sewing(spine,thread,.0027,stitchLines,.017);
  rings(spine,skin,""")
src=src.replace("  function shell(start,finish,material){\n    return lathe(cranium,material,finish-start+1,(i,a)=>{\n      const [x,ry,rz]=hood[start+i],s=Math.sin(a),c=Math.cos(a);","""  function hoodPoint(profile,a){
      const [x,ry,rz]=profile,s=Math.sin(a),c=Math.cos(a);""")
src=src.replace("    },64);\n  }\n  shell(0,13", """  }
  function shell(start,finish,material){
    return lathe(cranium,material,finish-start+1,(i,a)=>hoodPoint(hood[start+i],a),64);
  }
  shell(0,13""")
src=src.replace("  // Tucked seam", """  const hoodLines=[.12,.44].map(t=>Array.from({length:65},(_,i)=>{
    const a=i*tau/64;
    const A=hoodPoint(hood[12],a),B=hoodPoint(hood[13],a);
    return [A[0]*(1-t)+B[0]*t+.0015,A[1]*(1-t)+B[1]*t+.001*Math.sin(a),A[2]*(1-t)+B[2]*t+.001*Math.cos(a)];
  }));
  const crown=hood.slice(0,13).reverse().map(q=>hoodPoint(q,pi/2));
  for(const pt of crown)pt[1]+=.001;
  sewing(cranium,thread,.0027,hoodLines,.023);
  sewing(cranium,edge,.0029,[crown],.021);
  // Tucked seam""")
src=src.replace("    rings(palm,rib,[[-.078,0],[-.074,.099],[-.065,.113],[-.018,.118],[.002,.116],[.008,.09],[.009,0]]);","""    knit(palm,rib,[[-.078,0],[-.074,.099],[-.065,.113],[-.018,.118],[.002,.116],[.008,.09],[.009,0]],28);
    sewing(arm,thread,.0023,[contour(.14,.137,-.422,1,.031),contour(.14,.137,-.41,1,.029)],.02);""")
src=src.replace("    rings(shin,cuff,[[-.416,0],[-.414,.089],[-.408,.112],[-.395,.118],[-.344,.119],[-.332,.11],[-.328,0]]);", """    knit(shin,cuff,[[-.416,0],[-.414,.089],[-.408,.112],[-.395,.118],[-.344,.119],[-.332,.11],[-.328,0]],29);
    sewing(shin,navyThread,.0022,[contour(.119,.119,-.39),contour(.119,.119,-.38)],.018);""")
src=src.replace("    const strap=ball(foot,white,.125,.098,0,.046,.031,.105);strap.rotation.z=-.27;", """    // Soft bumper, tread, curved vamp overlay and a raised single velcro strap.
    rings(foot,welt,[[-.009,.161,.13,.098],[-.006,.166,.132,.098],[.002,.168,.134,.098],[.01,.166,.132,.098]],.74);
    sewing(foot,rubber,.0026,[contour(.162,.131,-.02,.72,.098)],.023);
    rings(foot,white,[[.117,.104,.111,.025],[.126,.105,.112,.018],[.144,.096,.107,.012],[.155,.081,.082,.008]],.82);
    const strap=group(foot,.126,.099,0);
    strap.rotation.z=-.33;
    rings(strap,white,[[-.01,0,0],[-.009,.039,.104],[.001,.044,.11],[.014,.046,.107],[.027,.044,.093],[.032,.036,.081],[.032,0,0]],.46);
    sewing(strap,tongue,.0021,[contour(.037,.083,.032,.46)],.014);
    sewing(foot,tongue,.0022,[contour(.164,.129,.036,.81,.095)],.017);""")
Path("player/model3d.js").write_text(src)
