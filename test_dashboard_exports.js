/* Real Chrome export-button smoke test; outputs retained privately. */
const fs=require('fs'),os=require('os'),path=require('path'),{spawn}=require('child_process'),{pathToFileURL}=require('url');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 const profile=fs.mkdtempSync(path.join(os.tmpdir(),'clrr-export-')),out=path.join(__dirname,'QA','EXPORT_TEST');
 fs.mkdirSync(out,{recursive:true});const names=['CLRR_aggregate_2026-09-11_5pct.csv','CLRR_anonymous_selection_2026-09-11.csv'];
 for(const n of names)if(fs.existsSync(path.join(out,n)))fs.renameSync(path.join(out,n),path.join(out,Date.now()+'_'+n));
 const proc=spawn('C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',['--headless=new','--disable-gpu','--disable-extensions','--disable-background-networking','--no-first-run','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore',windowsHide:true});
 let ws;
 try{
  const f=path.join(profile,'DevToolsActivePort');for(let i=0;i<100&&!fs.existsSync(f);i++)await sleep(100);
  const port=fs.readFileSync(f,'utf8').split(/\r?\n/)[0],pages=await(await fetch('http://127.0.0.1:'+port+'/json/list')).json();
  ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j;});
  let id=0;const pending=new Map();ws.onmessage=e=>{const m=JSON.parse(e.data);if(pending.has(m.id)){const [r,j]=pending.get(m.id);pending.delete(m.id);m.error?j(Error(m.error.message)):r(m.result);}};
  const send=(method,params={})=>new Promise((r,j)=>{let i=++id;pending.set(i,[r,j]);ws.send(JSON.stringify({id:i,method,params}));});
  await send('Page.setDownloadBehavior',{behavior:'allow',downloadPath:out});
  await send('Page.navigate',{url:pathToFileURL(path.join(__dirname,'index.html')).href+'?day=2026-09-11&budget=0.05'});
  let ready=false;for(let i=0;i<100;i++){let r=await send('Runtime.evaluate',{expression:"document.body?.dataset.runStatus==='pass'",returnByValue:true});if(r.result.value){ready=true;break;}await sleep(100);}
  if(!ready)throw Error('Dashboard failed to initialize');
  await send('Runtime.evaluate',{expression:"document.getElementById('export').click();document.getElementById('exportSelected').click();"});
  for(let i=0;i<100&&!names.every(n=>fs.existsSync(path.join(out,n)));i++)await sleep(100);
  const counts=names.map(n=>fs.readFileSync(path.join(out,n),'utf8').trim().split(/\r?\n/).length-1);
  if(counts[0]!==10||counts[1]!==91)throw Error('Unexpected row counts '+counts);
  const result={status:'PASS',case:'2026-09-11, 5%, original severity',aggregate_method_rows:counts[0],anonymous_selection_rows:counts[1],files:names};
  fs.writeFileSync(path.join(__dirname,'browser_export_test.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));
 }finally{if(ws)ws.close();proc.kill();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
