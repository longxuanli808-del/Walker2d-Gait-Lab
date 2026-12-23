const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync('../../../outputs/Train5080/Phase4E5/Trial-view.html','utf8');
const sections=[...html.matchAll(/<section id="s(\d+)">([\s\S]*?)<\/section>/g)].map(([,seed,part])=>{
 const children=[],box={replaceChildren(){children.length=0},append(x){children.push(x.textContent)}};
 const tiles=[...part.matchAll(/<button [^>]*data-col="(\d+)"/g)].map(([,col])=>({dataset:{col},setAttribute(k,v){this[k]=v},addEventListener(e,fn){this[e]=fn}}));
 assert.equal(tiles.length,40);
 const data=part.match(/<script type="application\/json">([\s\S]*?)<\/script>/)[1];
 return {seed,tiles,children,data:JSON.parse(data),querySelector(sel){return sel==='script'?{textContent:data}:box},querySelectorAll(){return tiles}};
});
const code=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
vm.runInNewContext(code,{document:{querySelectorAll(){return sections},createElement(){return {}}}});
assert.equal(sections.length,+process.argv[2]);
for(const s of sections){
 for (const tile of s.tiles) {
   tile.click();
   const group=s.data[Number(tile.dataset.col)];
   assert.deepEqual(s.children,['Start '+group[0],group[1],group[2]]);
   assert.equal(s.tiles.filter(x=>x['aria-pressed']==='true').length,2);
 }
 console.log(s.seed,'All 40 selections verified.');
}
