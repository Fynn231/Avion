const { chromium }=require(process.env.AVION_PLAYWRIGHT || 'playwright');
const { pathToFileURL }=require('node:url');
const { join }=require('node:path');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-background-networking','--no-first-run']});
 try{
 for(const [width,height] of [[1280,820],[390,720]]){
  const page=await browser.newPage({viewport:{width,height},reducedMotion:'reduce'}),errors=[],remote=[];
  await page.route(/^https?:/,r=>{remote.push(r.request().url());return r.abort()}); page.on('pageerror',e=>errors.push(e.message));
  await page.goto(pathToFileURL(join(__dirname,'index.html')).href);
  const role=(name)=>page.getByRole('button',{name,exact:true});
  const state=(value)=>page.waitForFunction(v=>document.body.dataset.state===v,value,{timeout:12000});
  await role('Play sample turn').click(); await state('listening');
  await role('Anime avatar').click(); assert.equal(await role('Anime avatar').getAttribute('aria-pressed'),'true'); assert(await page.locator('#avatar').isVisible());
  await state('thinking'); await state('speaking');
  await page.waitForFunction(()=>document.querySelector('audio').currentTime > .18);
  await role('Interrupt').click(); await state('interrupted');
  assert(await page.locator('audio').evaluate(a=>a.paused && !a.ended));
  await role('Celestial').click(); assert.equal(await page.locator('body').getAttribute('data-theme'),'celestial');
  await role('Orb').click(); assert(await page.locator('#orb').isVisible());
  await role('Play sample turn').click(); await state('speaking'); await state('ready');
  assert(await page.locator('audio').evaluate(a=>a.ended));
  assert(await page.locator('#answer').isVisible());
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]); assert.deepEqual(remote,[]);
  if(process.env.AVION_SCREENSHOTS){ await page.screenshot({path:join(process.env.AVION_SCREENSHOTS,`avion-${width}-orb.png`),fullPage:true}); await role('Anime avatar').click(); await role('Obsidian').click(); await page.screenshot({path:join(process.env.AVION_SCREENSHOTS,`avion-${width}-avatar.png`),fullPage:true}); }
  console.log(`${width}×${height}: switch mid-turn, media pause, replay to end, both palettes, no overflow/errors/network`); await page.close();
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
