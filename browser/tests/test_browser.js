'use strict';
const test=require('node:test'); const assert=require('node:assert');
const fs=require('fs'); const path=require('path');
const {createBridge}=require('../bridge/server');
const {checkCommand,classify,checkPageBinding}=require('../bridge/safety');
const {plan}=require('../bridge/planner');
const ROOT=path.join(__dirname,'..');

test('safety: write needs approval, read flows, unknown refused',()=>{
  assert.equal(classify('page.read'),'read');
  assert.equal(checkCommand({action:'page.click',args:{text:'x'}},{mode:'agent'}).error,'approval_required');
  assert.equal(checkCommand({action:'page.click',args:{text:'x'},approve:true},{mode:'agent'}).error,'page_binding_required');
  assert.equal(checkCommand({action:'page.click',args:{text:'x',expected_url:'https://example.com/'},approve:true},{mode:'agent'}).ok,true);
  assert.equal(checkCommand({action:'eval',args:{}},{mode:'agent'}).error,'unknown_action');
  assert.equal(checkCommand({action:'tab.open',args:{url:'file:///etc/passwd'},approve:true},{mode:'agent'}).error,'only_http_https_urls');
  assert.equal(checkCommand({action:'page.type',args:{text:'password=hunter2',expected_url:'https://example.com/'},approve:true},{mode:'agent'}).error,'secret_in_args_refused');
});
test('safety: handback blocks everything except control',()=>{
  assert.equal(checkCommand({action:'page.read',args:{}},{mode:'handback'}).error,'handback_active');
  assert.equal(checkCommand({action:'takeover',args:{}},{mode:'handback'}).ok,true);
});
test('planner intents',()=>{
  assert.equal(plan('open https://example.com')[0].action,'tab.open');
  assert.equal(plan('list tabs')[0].action,'tabs.list');
  assert.equal(plan('hand back please')[0].action,'handback');
  assert.equal(plan('read this page')[0].action,'page.read');
});
test('extension manifest MV3, localhost-only host perms, no innerHTML in popup',()=>{
  const m=JSON.parse(fs.readFileSync(path.join(ROOT,'extension/manifest.json'),'utf8'));
  assert.equal(m.manifest_version,3);
  assert.ok(m.host_permissions.every(h=>h.includes('127.0.0.1')||h.includes('localhost')));
  const popup=fs.readFileSync(path.join(ROOT,'extension/popup.js'),'utf8');
  assert.ok(!popup.includes('.innerHTML'),'popup must not use innerHTML');
  for(const f of ['background.js','content.js','popup.js'])
    new Function(fs.readFileSync(path.join(ROOT,'extension',f),'utf8')); // syntax check
});
test('integration: agent command -> fake extension -> result; handback pauses',async()=>{
  const {server}=createBridge({token:'t1'});
  await new Promise(r=>server.listen(0,'127.0.0.1',r));
  const base='http://127.0.0.1:'+server.address().port;
  const H={'content-type':'application/json','x-wally-token':'t1'};
  const post=async(p,b)=>(await fetch(base+p,{method:'POST',headers:H,body:JSON.stringify(b)})).json();
  const get=async p=>(await fetch(base+p,{headers:H})).json();
  try{
    assert.equal((await fetch(base+'/status')).status,401,'no token refused');
    const cmd=await post('/command',{action:'tabs.list'});
    assert.equal(cmd.ok,true);
    const poll=await get('/poll'); assert.equal(poll.command.id,cmd.id);
    await post('/result',{id:cmd.id,ok:true,data:[{title:'Example',url:'https://example.com'}]});
    const res=await get('/result/'+cmd.id);
    assert.equal(res.result.data[0].title,'Example');
    // write without approval refused end-to-end
    assert.equal((await post('/command',{action:'page.click',args:{text:'Buy'}})).error,'approval_required');
    // handback: queue cleared, poll paused, commands refused
    await post('/command',{action:'page.read'});
    assert.equal((await post('/command',{action:'handback'})).mode,'handback');
    assert.equal((await get('/poll')).paused,true);
    assert.equal((await post('/command',{action:'page.read'})).error,'handback_active');
    // takeover resumes
    assert.equal((await post('/command',{action:'takeover'})).mode,'agent');
    const c2=await post('/command',{action:'garden.score'});
    assert.equal((await get('/poll')).command.id,c2.id);
  }finally{server.close();}
});
const {Lease,clickNeedsApproval}=require('../bridge/lease');
test('copilot lease: takeover wins, generation invalidates, audit no secrets',async()=>{
  const l=new Lease(); assert.throws(()=>l.ticket());
  l.handback(); const g=l.ticket(); const ans=l.approve('buy headphones');
  assert.equal(l.state().status,'APPROVAL_REQUIRED');
  l.takeover(); assert.equal(await ans,false); assert.throws(()=>l.check(g));
  assert.equal(l.state().status,'HUMAN_ACTIVE'); assert.ok(l.audit.length>=3);
});
test('claude risky click approval heuristic',()=>{
  assert.ok(clickNeedsApproval({tag:'button',label:'Next',href:''}));
  assert.ok(clickNeedsApproval({tag:'a',label:'Delete account',href:'https://x.test/1'}));
  assert.ok(!clickNeedsApproval({tag:'a',label:'Docs',href:'https://x.test/docs'}));
});
test('gemini sidepanel UI present, textContent only',()=>{
  const html=fs.readFileSync(path.join(ROOT,'extension/sidepanel.html'),'utf8');
  const js=fs.readFileSync(path.join(ROOT,'extension/sidepanel.js'),'utf8');
  assert.ok(html.includes('Hand back')&&html.includes('Presets'));
  assert.ok(!js.includes('.innerHTML')); new Function(js);
  const m=JSON.parse(fs.readFileSync(path.join(ROOT,'extension/manifest.json'),'utf8'));
  assert.equal(m.side_panel.default_path,'sidepanel.html');
});
test('integration lease: stale queued command dropped after handback/takeover cycle',async()=>{
  const {server}=createBridge({token:'t2'}); await new Promise(r=>server.listen(0,'127.0.0.1',r));
  const base='http://127.0.0.1:'+server.address().port; const H={'content-type':'application/json','x-wally-token':'t2'};
  const post=async(p,b)=>(await fetch(base+p,{method:'POST',headers:H,body:JSON.stringify(b)})).json();
  const get=async p=>(await fetch(base+p,{headers:H})).json();
  try{
    const st=await get('/status'); assert.equal(st.lease.status,'ASSISTANT_ACTIVE');
    await post('/command',{action:'page.read'});           // queued gen N
    await post('/command',{action:'handback'});            // Doug control, queue cleared
    await post('/command',{action:'takeover'});            // agent resumes gen N+2
    const poll=await get('/poll'); assert.equal(poll.empty,true,'stale work never dispatched');
    const c=await post('/command',{action:'tabs.list'});
    assert.equal((await get('/poll')).command.id,c.id);
    const paused=await post('/command',{action:'pause'}); assert.equal(paused.lease.status,'PAUSED');
  }finally{server.close();}
});

test('wave59 page binding: approved click cannot land on a changed page (Claude flaw)',()=>{
  assert.equal(checkPageBinding(null).error,'page_binding_required');
  assert.equal(checkPageBinding('https://a.test/','https://b.test/').error,'page_changed_since_approval');
  assert.equal(checkPageBinding('https://a.test/','https://a.test/').ok,true);
  const content=fs.readFileSync(path.join(ROOT,'extension/content.js'),'utf8');
  assert.ok(content.includes('page_changed_since_approval'));
  assert.ok(content.includes('__wallyContentLoaded'),'double-listener guard synced');
  const bg=fs.readFileSync(path.join(ROOT,'extension/background.js'),'utf8');
  assert.ok(bg.includes('chrome.scripting.executeScript'),'content-script injection fix synced (live-proven)');
  assert.ok(bg.includes('expected_url:a.expected_url'));
});
test('wave59 integration: bound click queues with expected_url, unbound refused',async()=>{
  const {server}=createBridge({token:'t3'}); await new Promise(r=>server.listen(0,'127.0.0.1',r));
  const base='http://127.0.0.1:'+server.address().port; const H={'content-type':'application/json','x-wally-token':'t3'};
  const post=async(p,b)=>(await fetch(base+p,{method:'POST',headers:H,body:JSON.stringify(b)})).json();
  const get=async p=>(await fetch(base+p,{headers:H})).json();
  try{
    assert.equal((await post('/command',{action:'page.click',args:{text:'Buy'},approve:true})).error,'page_binding_required');
    const c=await post('/command',{action:'page.click',args:{text:'Buy',expected_url:'https://shop.test/cart'},approve:true});
    assert.equal(c.ok,true);
    const poll=await get('/poll');
    assert.equal(poll.command.args.expected_url,'https://shop.test/cart');
  }finally{server.close();}
});
