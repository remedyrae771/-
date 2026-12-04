const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
p.on('console',m=>console.log('LOG',m.text()));p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('file://'+__dirname+'/scene.html');await p.evaluate(()=>window.ready);
const ts=process.argv[2].split(',').map(Number);fs.mkdirSync(__dirname+'/shots',{recursive:true});
for(const t of ts){const t0=Date.now();const n=await p.evaluate(t=>window.renderFrame(t),t);
const d=await p.evaluate(()=>document.getElementById('c').toDataURL('image/jpeg',0.9));
fs.writeFileSync(`${__dirname}/shots/t${t.toFixed(2).padStart(5,"0")}.jpg`,Buffer.from(d.split(',')[1],'base64'));console.log(t,n,Date.now()-t0,'ms')}
await b.close()})();
