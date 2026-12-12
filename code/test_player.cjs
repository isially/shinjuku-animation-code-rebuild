const puppeteer=require(process.env.PUPPETEER_MODULE||'puppeteer-core');
const {pathToFileURL}=require('node:url');const path=require('node:path');
(async()=>{
 const executablePath=process.env.BROWSER_EXECUTABLE||process.env.PUPPETEER_EXECUTABLE_PATH;
 if(!executablePath)throw new Error('Set BROWSER_EXECUTABLE to the installed Chromium/Edge executable.');
 const browser=await puppeteer.launch({headless:true,executablePath,args:['--no-sandbox','--allow-file-access-from-files']});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:1000}});page.on('pageerror',e=>{throw e});
  await page.goto(pathToFileURL(path.resolve(__dirname,'compare.html')).href,{waitUntil:'load'});
  await page.waitForFunction(()=>document.querySelector('#a').readyState>=1&&document.querySelector('#b').readyState>=1,{timeout:30000});
  const metadata=await page.evaluate(()=>Object.fromEntries(['a','b'].map(k=>{const v=document.querySelector('#'+k);return[k,{duration:v.duration,width:v.videoWidth,height:v.videoHeight}]})));
  await page.$eval('#seek',e=>{e.value='60';e.dispatchEvent(new Event('input',{bubbles:true}))});
  await page.waitForFunction(()=>Math.abs(document.querySelector('#a').currentTime-60)<.2&&Math.abs(document.querySelector('#b').currentTime-60)<.2,{timeout:10000});
  const at60=await page.evaluate(()=>[document.querySelector('#a').currentTime,document.querySelector('#b').currentTime]);
  console.log(JSON.stringify({metadata,seek60:at60,pass:metadata.a.width===1910&&metadata.b.width===1910&&Math.abs(at60[0]-at60[1])<.2},null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
