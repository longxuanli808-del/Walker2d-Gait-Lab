const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64/chrome-headless-shell'});
 try{
 const page=await browser.newPage({viewport:{width:1440,height:1050},deviceScaleFactor:1});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 await page.goto("http://127.0.0.1:8767/");
 await page.waitForFunction(()=>document.querySelector('#source')?.textContent?.includes('Preview'), null,{timeout:11000});
 await page.waitForTimeout(750);
 console.log(await page.locator('body').innerText().then(t=>t.slice(0,1650)));
 await page.screenshot({path:'desktop.png',fullPage:true});
 await page.click('#play'); await page.selectOption('#step','0');
 await page.waitForFunction(()=>document.querySelector('#source').textContent.includes('Preview · 0 steps'),null,{timeout:4500});
 await page.click('#mode [data-v=raw]');await page.click('#rates [data-v="2"]');
 await page.click('#tour'); await page.waitForTimeout(4600);
 console.log('Tour',await page.locator('#source').innerText());
 await page.click('#follow');
 await page.selectOption('#metric0','peak20_bw');
 await page.selectOption('#metric1','std');
 await page.click('#mode [data-v=both]');
 await page.waitForTimeout(700);
 await page.setViewportSize({width:390,height:844});await page.waitForTimeout(400);
 await page.screenshot({path:'mobile.png',fullPage:true});
 console.log('mobile width',await page.evaluate(()=>[document.body.scrollWidth,innerWidth]));
 console.log('display issues',errors);
 assert.equal(errors.length,0);
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
