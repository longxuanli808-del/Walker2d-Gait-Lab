const {chromium}=require('playwright'), {pathToFileURL}=require('url'), path=require('path'), fs=require('fs'),assert=require('assert');
(async()=>{
const browser=await chromium.launch({headless:true, executablePath:process.env.CHROME_BIN||undefined});
try{
let pg=await browser.newPage(),errors=[];
pg.on('pageerror',e=>errors.push(e.message));
const dir=path.resolve(__dirname,'../../../outputs/Train5080/Phase7-Continuous');
await pg.goto(pathToFileURL(path.join(dir,'Report.html')).href);
const csv=fs.readFileSync(path.join(dir,'Paired-changes.csv'),'utf-8').trim().split(/\r?\n/).slice(1).map(row=>row.split(','));
for(const width of [1250,800,720,375,320]){
await pg.setViewportSize({width,height:910})
for(const pair of ['FC','FH','CU','HU','HC','FU']){
await pg.selectOption('#choice',pair)
const results=await pg.evaluate(()=>{const r=document.querySelector('article:not([hidden])');return [r.dataset.pair,document.querySelectorAll('article:not([hidden])').length,[...r.querySelectorAll('.metric')].map(m=>[m.querySelectorAll('.dot').length,parseFloat(m.querySelector('.delta b').innerText.replace('−','-'))]),document.documentElement.scrollWidth,document.querySelectorAll('tbody tr').length]});
assert.equal(results[0],pair);assert.equal(results[1],1);assert.equal(results[2].length,7);assert(results[3]<=width);assert.equal(results[4],12);
const actual=csv.filter(v=>v[1].replace('-','')===pair&&v[2]==='both')
results[2].forEach(([n,value],idx)=>{assert.equal(n,+actual[idx][4]);assert(Math.abs(value-actual[idx][9])<.0051)})
if(width===1250&&pair==='FC')await pg.screenshot({path:path.resolve(__dirname,'check.png')})
}
console.log(width,'6/6 contrasts OK')
}
for(const link of await pg.locator('footer a').evaluateAll(a=>a.map(l=>l.getAttribute('href'))))assert(fs.existsSync(path.join(dir,link)))
assert.deepStrictEqual(errors,[])
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)})
