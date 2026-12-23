const fs=require('fs'),assert=require('assert'),vm=require('vm');
const {createCanvas,loadImage}=require('../export/node_modules/@napi-rs/canvas');
const base=__dirname+'/../../../../outputs/Train5080/B2/';
const canvas=createCanvas(1330,940);
const el={};
function node(id){
 const orig=id==='stage'?canvas:(['field','chart'].includes(id)?createCanvas(1500,698):{});
 return Object.assign(orig,{clientWidth:1330,clientHeight:940,dataset:{},children:[],style:{},classList:{add(){},remove(){},toggle(){}},getBoundingClientRect:()=>({top:id==='footer'?812:0,bottom:id==='views'?107:940}),setAttribute(k,v){this[k]=v},appendChild(t){this.children.push(t)},setPointerCapture(){}});
}
function get(id){return el[id]||(el[id]=node(id))}
get('views').children=[0,40,90,180].map(deg=>({dataset:{deg:String(deg)},setAttribute(k,v){this[k]=v}}));
get('rates').children=[.25,.5,1].map(r=>({dataset:{r},classList:{toggle(){}}}));
get('chart').clientHeight=104;get('chart').clientWidth=468;
async function run(){
 let frame;
 const map=await loadImage(__dirname+'/atlas.png');
 const go=name=>{
 const vmctx={document:{getElementById:get,querySelector:get,createElement:node},console,window:{addEventListener(){}},requestAnimationFrame(cb){frame=cb;return 1},cancelAnimationFrame(){frame=null},addEventListener(){},devicePixelRatio:1,Image:class{constructor(){return map}}};
 const html=fs.readFileSync(base+name,'utf8');let src=html.split('<script>')[1].split('</script>')[0].replace(/map\.src=.*;/,'map.onload();');
 vm.runInNewContext(src,vmctx);
 return vmctx};
 const v=go('B2-六方块预览.html');
 assert.equal(get('views').children[1]['aria-pressed'],'true');
 get('stand').onclick();assert.equal(get('stand')['aria-pressed'],'true');
 get('play').onclick();frame(1);frame(49);assert(get('time').value>250);
 get('rate').onclick();get('time').value='345';get('time').oninput();
 for(const btn of get('views').children)btn.onclick();
 canvas.onpointerdown({button:0,pointerId:1,clientX:40,clientY:70});canvas.onpointermove({pointerId:1,clientX:170,clientY:32});canvas.onlostpointercapture();canvas.ondblclick();
 get('time').value='500';get('time').oninput();
 fs.writeFileSync(__dirname+'/pose-check.png',canvas.toBuffer('image/png'));
 const g=go('B2-步态诊断.html');assert.equal(get('flight').textContent,'63.0%');assert.equal(get('tiles').children.length,20);
 fs.writeFileSync(__dirname+'/gait-check.png',get('field').toBuffer('image/png'));
 get('seek').value=91;get('seek').oninput();assert(get('ep').textContent.includes('第 2 回合'));
 for(let j=0;j<200;j++){get('seek').value=j;get('seek').oninput()}
 console.log(get('caption').textContent,get('flight').textContent,'all renders passed')
}
run().catch(e=>{console.error(e);process.exit(1)})
