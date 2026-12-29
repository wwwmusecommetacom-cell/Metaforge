'use strict';
// Agent CLI: node bridge/cli.js tabs|open <url>|read|click <text>|type "<text>"|screenshot|garden|handback|takeover|status|plan "<intent>"
const BASE=process.env.WALLY_BROWSER_URL||'http://127.0.0.1:8765';
const TOKEN=process.env.WALLY_BROWSER_TOKEN||'wally-local-dev';
async function api(path,opts={}){
  const r=await fetch(BASE+path,{...opts,headers:{'content-type':'application/json','x-wally-token':TOKEN,...(opts.headers||{})}});
  return {status:r.status,json:await r.json().catch(()=>({}))};
}
async function runCommand(action,args={},approve=false,waitMs=15000){
  const {status,json}=await api('/command',{method:'POST',body:JSON.stringify({action,args,approve})});
  if(!json.ok) return {ok:false,status,...json};
  if(!json.id) return json; // handback/takeover
  const t0=Date.now();
  while(Date.now()-t0<waitMs){
    const r=await api('/result/'+json.id);
    if(r.json.ok) return {ok:r.json.result.ok,id:json.id,...r.json.result};
    await new Promise(s=>setTimeout(s,250));
  }
  return {ok:false,error:'timeout_waiting_extension',id:json.id,hint:'Is the extension loaded and polling?'};
}
async function main(argv){
  const [cmd,...rest]=argv; const approve=rest.includes('--approve');
  const arg=rest.filter(a=>a!=='--approve').join(' ');
  const map={tabs:['tabs.list',{}],read:['page.read',{}],screenshot:['screenshot',{}],garden:['garden.score',{}],
    handback:['handback',{}],takeover:['takeover',{}],open:['tab.open',{url:arg}],click:['page.click',{text:arg}],type:['page.type',{text:arg}]};
  if(cmd==='status'){console.log(JSON.stringify((await api('/status')).json,null,2));return;}
  if(cmd==='plan'){console.log(JSON.stringify((await api('/plan',{method:'POST',body:JSON.stringify({intent:arg})})).json,null,2));return;}
  if(!map[cmd]){console.error('usage: tabs|open <url>|read|click <text>|type "<text>"|screenshot|garden|handback|takeover|status|plan "<intent>" [--approve]');process.exit(2);}
  const [action,args]=map[cmd];
  if(action==='page.click'||action==='page.type'){
    // Bind approval to the exact page: --url wins, else read current page.
    const ui=rest.indexOf('--url');
    if(ui>=0&&rest[ui+1]) args.expected_url=rest[ui+1];
    else{
      const page=await runCommand('page.read',{});
      if(!page.ok||!page.data||!page.data.url){
        console.log(JSON.stringify({ok:false,error:'page_binding_read_failed',detail:page},null,2));process.exit(1);
      }
      args.expected_url=page.data.url;
    }
    args.text=rest.filter((a,i)=>a!=='--approve'&&a!=='--url'&&rest[i-1]!=='--url').join(' ');
  }
  console.log(JSON.stringify(await runCommand(action,args,approve||['tab.open'].includes(action)),null,2));
}
if(require.main===module) main(process.argv.slice(2));
module.exports={api,runCommand};
