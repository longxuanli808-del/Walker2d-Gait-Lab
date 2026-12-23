'use strict';
const el=id=>document.getElementById(id),stage=el('stage'),slider=el('yaw'),photo=el('photo'),detail=el('details');
const poses=Array.from(document.querySelectorAll('[data-pose]')),views=Array.from(document.querySelectorAll('[data-yaw]'));
let pose='stride',yaw=30,tilt=8,zoom=1,live=false,drag=null,timer=null,renderer,character,scene,camera,lights,shade,prevPose;
const clamp=(x,min,max)=>Math.max(min,Math.min(max,x)),rad=Math.PI/180;
function imageURL(id,angle){return 'data:image/webp;base64,'+angles[id][Math.round(angle/5)%72];}
function stop(){if(timer!==null)clearInterval(timer);timer=null;el('turn').textContent='↻  Spin';}
function activate(){
 const T=window.THREE;
 renderer=new T.WebGLRenderer({canvas:el('canvas'),alpha:true,antialias:true,preserveDrawingBuffer:true});
 renderer.setPixelRatio(Math.min(2,window.devicePixelRatio||1));
 renderer.outputColorSpace=T.SRGBColorSpace;renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
 scene=new T.Scene();character=buildB2(T);scene.add(character.root);
 camera=new T.OrthographicCamera(-1,1,1,-1,.01,20);
 const target=new T.Object3D();target.position.y=.7;scene.add(target);
 const ambient=new T.HemisphereLight(0xfffbf3,0xffeee6,1.86);scene.add(ambient);
 lights=[[0xfff5e9,2.04],[0xfff3dd,1.35],[0xe1edff,.48]].map(([color,power])=>{
  const light=new T.DirectionalLight(color,power);light.target=target;scene.add(light);return light;
 });
 const key=lights[0];key.castShadow=true;key.shadow.mapSize.set(1536,1536);key.shadow.bias=-.0002;key.shadow.normalBias=.0017;
 Object.assign(key.shadow.camera,{left:-1.4,right:1.4,top:1.4,bottom:-1.4,near:.1,far:9});key.shadow.camera.updateProjectionMatrix();
 shade=new T.Mesh(new T.PlaneGeometry(10,10),new T.ShadowMaterial({color:0x334d78,opacity:.18}));
 shade.rotation.x=-Math.PI/2;shade.position.y=-.001;shade.receiveShadow=true;scene.add(shade);
}
function paintLive(){
 const w=stage.clientWidth,h=stage.clientHeight;
 if(!h||!w)return;
 if(prevPose!==pose){character.pose(pose);prevPose=pose}
 if(renderer.domElement.clientWidth!==w||renderer.domElement.clientHeight!==h||renderer.domElement.width!==Math.floor(w*renderer.getPixelRatio())||renderer.domElement.height!==Math.floor(h*renderer.getPixelRatio()))renderer.setSize(w,h,false);
 let ratio=w/h,scale=.86/zoom*Math.max(1,.75/ratio);
 Object.assign(camera,{left:-scale*ratio,right:scale*ratio,top:scale,bottom:-scale});camera.updateProjectionMatrix();
 let a=yaw*rad,b=tilt*rad,offset=pose==='hello'?.092:0;
 camera.position.set(offset+Math.sin(a)*Math.cos(b)*4,.712+Math.sin(b)*4,Math.cos(a)*Math.cos(b)*4);camera.lookAt(offset,.712,0);
 lights.forEach((l,i)=>{const angle=a+[-.75,2.35,.91][i];l.position.set(Math.sin(angle)*3,[4.4,3.1,1.8][i],Math.cos(angle)*3)});
 shade.visible=tilt>0;renderer.render(scene,camera);
}
function selected(button,state){button.setAttribute('aria-pressed',String(state))}
function show(){
 yaw=(yaw%360+360)%360;
 const display=(live?Math.round(yaw):Math.round(yaw/5)*5)%360;
 slider.value=String(Math.round(display/5)*5);el('angle').textContent=display+'°';
 poses.forEach(b=>selected(b,b.dataset.pose===pose));views.forEach(b=>selected(b,Number(b.dataset.yaw)===display));
 selected(el('orbit'),live);selected(el('studio'),!live);
 el('frame').hidden=live;el('canvas').hidden=!live;
 if(live)paintLive();
 else {
  const key=pose+display;
  if(photo.dataset.key!==key){photo.src=imageURL(pose,display);photo.dataset.key=key}
  el('frame').style.transform='scale('+zoom+')';
 }
 el('closer').disabled=zoom>=1.65;el('further').disabled=zoom<=.7;
}
function failToStudio(){
 live=false;el('orbit').disabled=true;
 detail.textContent='Free orbit requires WebGL. Studio still supports a full turn in every pose. These poses are hand-authored.';
 el('help').textContent='Drag left or right to rotate.';show();
}
el('orbit').onclick=()=>{stop();try{if(!renderer)activate();live=true;show()}catch(e){console.warn(e);failToStudio()}};
el('canvas').addEventListener('webglcontextlost',failToStudio);
el('studio').onclick=()=>{stop();live=false;tilt=8;show()};
for(const b of views)b.onclick=()=>{stop();yaw=Number(b.dataset.yaw);tilt=8;show()};
for(const b of poses){b.querySelector('img').src=imageURL(b.dataset.pose,0);b.onclick=()=>{pose=b.dataset.pose;show()}}
el('turn').onclick=()=>{if(timer!==null){stop();return}el('turn').textContent='Ⅱ  Pause';timer=setInterval(()=>{yaw+=(live?2:5);show()},live?45:105)};
function magnify(v){zoom=clamp(Math.round((zoom+v)*100)/100,.7,1.65);show()}
el('closer').onclick=()=>magnify(.15);el('further').onclick=()=>magnify(-.15);
el('reset').onclick=()=>{stop();zoom=1;yaw=30;tilt=8;show()};
slider.oninput=()=>{stop();yaw=Number(slider.value);show()};
stage.onpointerdown=e=>{stop();stage.setPointerCapture(e.pointerId);drag={x:e.clientX,y:e.clientY,angle:yaw,t:tilt,id:e.pointerId}};
stage.onpointermove=e=>{if(!drag||drag.id!==e.pointerId)return;
 yaw=drag.angle-(e.clientX-drag.x)*230/Math.min(stage.clientWidth,675);
 if(live)tilt=clamp(drag.t+(e.clientY-drag.y)*.33,-68,80);show()};
stage.onlostpointercapture=stage.onpointerup=stage.onpointercancel=()=>{drag=null};
stage.onkeydown=e=>{
 if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;
 e.preventDefault();stop();
 if(e.key==='ArrowLeft')yaw-=5;if(e.key==='ArrowRight')yaw+=5;
 if(e.key==='ArrowUp'||e.key==='ArrowDown'){
 const delta=e.key==='ArrowUp'?1:-1;
 if(live)tilt=clamp(tilt+5*delta,-68,80);else magnify(delta*.1);
 }
 show();
};
window.addEventListener('resize',()=>{if(live)show()});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
show();
