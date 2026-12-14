const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:760,height:950}});
await p.goto('http://localhost:8000/tmp_teste/t.html');await p.waitForTimeout(15000);
for(const f of p.frames()){try{console.log('FRAME',f.url().slice(0,80));console.log((await f.evaluate(()=>document.body.innerText)).slice(0,3000))}catch(e){}}
const buf=await p.screenshot();console.log('PNG64:'+buf.toString('base64'));await b.close()})();
