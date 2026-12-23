const vm=require('vm'),fs=require('fs'),{createCanvas}=require('../export/node_modules/@napi-rs/canvas');
const map={},get=id=>map[id]??=(id.startsWith('scene')?Object.assign(createCanvas(960,540),{clientWidth:640,clientHeight:360}):{setAttribute(){},insertAdjacentHTML(){},dataset:{},style:{},replaceChildren(...c){this.options=c}});
const window={addEventListener(){},devicePixelRatio:1};
const sandbox={window,document:{getElementById:get},requestAnimationFrame(){},ResizeObserver:class {observe(){}},Option:class{constructor(label,key){this.label=label;this.key=key}}};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync('check_archive.js','utf8'),sandbox);
const check=()=>{if(map.warning.textContent || map.stepPicker.options.length!==58) throw Error('Error: '+map.warning.textContent)};
check();
for(const v of map.stepPicker.options){
 map.stepPicker.value=v.key;map.stepPicker.onchange();check();
 if(!map.source.textContent.includes(Number(v.key).toLocaleString('en-US')+' steps'))throw Error('Out of sync');
}
for(const mode of ['raw','b2','both']) {
 vm.runInContext("mode='"+mode+"';frame=-1;draw()",sandbox);check()
}
for(const v of [0,2000000,4000000,10000000]) {
 map.stepPicker.value=v;map.stepPicker.onchange();check();
 console.log(v, map.msA.textContent, map.mA3.textContent, map.mB3.textContent)
}
console.log('All 58 pairs and three modes passed.');

