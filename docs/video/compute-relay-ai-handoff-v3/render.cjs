const fs=require('fs'),path=require('path'),pp=require('puppeteer-core');
const chrome=process.env.CHROME_PATH;
if(!chrome||!fs.existsSync(chrome))throw new Error('Set CHROME_PATH to a Chrome or Chromium executable.');
(async()=>{const browser=await pp.launch({executablePath:chrome,headless:true,args:['--allow-file-access-from-files']});
try{const page=await browser.newPage();await page.setViewport({width:1080,height:1920,deviceScaleFactor:1});await page.goto('file://'+path.join(__dirname,'index.html'));await page.evaluate(()=>ready.then(()=>true));await page.waitForFunction(()=>document.querySelector('audio').readyState>=1);
const duration=await page.evaluate(()=>document.querySelector('audio').duration),count=Math.ceil(duration*30),dir=process.env.FRAME_DIR||path.join(__dirname,'frames');fs.mkdirSync(dir,{recursive:true});
for(let i=0;i<count;i++){await page.evaluate(t=>draw(t),i/30);fs.writeFileSync(path.join(dir,String(i).padStart(4,'0')+'.jpg'),await page.screenshot({type:'jpeg',quality:92}));}
}finally{await browser.close()}})()
