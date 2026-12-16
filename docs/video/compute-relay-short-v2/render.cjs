const pp=require('puppeteer-core'),fs=require('fs');
const chrome=process.env.CHROME_PATH;
if(!chrome||!fs.existsSync(chrome))throw new Error('Set CHROME_PATH to a Chrome or Chromium executable.');
(async()=>{const b=await pp.launch({executablePath:chrome,headless:true,args:['--allow-file-access-from-files']});
try{const p=await b.newPage();await p.setViewport({width:1080,height:1920,deviceScaleFactor:1});await p.goto('file://'+__dirname+'/index.html');await p.evaluate(()=>ready.then(()=>true));
fs.mkdirSync('frames',{recursive:true});
for(let i=0;i<816;i++){await p.evaluate(t=>draw(t),i/30);fs.writeFileSync('frames/'+String(i).padStart(4,'0')+'.jpg',await p.screenshot({type:'jpeg',quality:94}));}
}finally{await b.close()}
})()
