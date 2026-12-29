'use strict';
// Wally AI Browser bridge: localhost-only command queue between an agent
// (Wally / ChatGPT cousin / Gemini / Claude, via CLI or HTTP) and the
// Chromium extension. The human can hand back / take over at any time.
const http=require('http'); const crypto=require('crypto');
const {checkCommand}=require('./safety'); const {plan}=require('./planner'); const {Lease,clickNeedsApproval}=require('./lease');
function createBridge(opts={}){
  const token=opts.token||process.env.WALLY_BROWSER_TOKEN||'wally-local-dev';
  const lease=new Lease(); lease.handback(); const state={mode:'agent',queue:[],results:new Map(),seq:0,extensionSeen:null,log:[],lease};
  function send(res,code,obj){const b=JSON.stringify(obj);res.writeHead(code,{'content-type':'application/json'});res.end(b);}
  function body(req){return new Promise(r=>{let d='';req.on('data',c=>{d+=c;if(d.length>1e6)req.destroy();});req.on('end',()=>{try{r(JSON.parse(d||'{}'));}catch{r({});}});});}
  const server=http.createServer(async(req,res)=>{
    const u=new URL(req.url,'http://127.0.0.1');
    if(req.headers['x-wally-token']!==token) return send(res,401,{ok:false,error:'bad_token'});
    if(req.method==='GET'&&u.pathname==='/status')
      return send(res,200,{ok:true,mode:state.mode,queued:state.queue.length,extensionSeen:state.extensionSeen,results:state.results.size,lease:lease.state(),audit:lease.audit.slice(-20)});
    if(req.method==='POST'&&u.pathname==='/plan'){const b=await body(req);return send(res,200,{ok:true,steps:plan(b.intent)});}
    if(req.method==='POST'&&u.pathname==='/command'){
      const cmd=await body(req);
      if(cmd.action==='handback'){state.mode='handback';state.queue.length=0;lease.takeover();return send(res,200,{ok:true,mode:state.mode,lease:lease.state(),note:'Human has control; queue cleared, generation bumped.'});}
      if(cmd.action==='takeover'){state.mode='agent';lease.handback();return send(res,200,{ok:true,mode:state.mode,lease:lease.state()});}
      if(cmd.action==='pause'){lease.pause();return send(res,200,{ok:true,lease:lease.state()});}
      if(cmd.action==='approve'||cmd.action==='deny'){return send(res,200,{ok:lease.decide(cmd.args&&cmd.args.id,cmd.action==='approve'),lease:lease.state()});}
      const chk=checkCommand(cmd,state);
      if(!chk.ok) return send(res,403,{ok:false,...chk});
      const id='cmd-'+(++state.seq)+'-'+crypto.randomBytes(3).toString('hex');
      state.queue.push({id,action:cmd.action,args:cmd.args||{},kind:chk.kind,at:Date.now(),generation:lease.generation}); lease.log('queued',cmd.action);
      state.log.push({id,action:cmd.action,at:Date.now()});
      return send(res,202,{ok:true,id,queued:state.queue.length});
    }
    if(req.method==='GET'&&u.pathname==='/poll'){ // extension side
      state.extensionSeen=new Date().toISOString();
      if(state.mode==='handback') return send(res,200,{ok:true,paused:true,mode:state.mode});
      let cmd=state.queue.shift();
      while(cmd&&cmd.generation!==lease.generation) cmd=state.queue.shift(); // stale lease work dropped
      if(!cmd) return send(res,200,{ok:true,empty:true,mode:state.mode,lease:lease.state()});
      return send(res,200,{ok:true,command:cmd,mode:state.mode});
    }
    if(req.method==='POST'&&u.pathname==='/result'){
      const b=await body(req); if(!b.id) return send(res,400,{ok:false,error:'id_required'});
      state.results.set(b.id,{ok:!!b.ok,data:b.data??null,error:b.error||null,at:Date.now()});
      return send(res,200,{ok:true});
    }
    if(req.method==='GET'&&u.pathname.startsWith('/result/')){
      const r=state.results.get(u.pathname.slice(8));
      return r?send(res,200,{ok:true,result:r}):send(res,404,{ok:false,error:'pending'});
    }
    return send(res,404,{ok:false,error:'not_found'});
  });
  return {server,state,token};
}
if(require.main===module){
  const port=Number(process.env.WALLY_BROWSER_PORT||8765);
  const {server}=createBridge();
  server.listen(port,'127.0.0.1',()=>console.log(`Wally AI Browser bridge http://127.0.0.1:${port} (localhost only)`));
}
module.exports={createBridge};
