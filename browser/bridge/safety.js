'use strict';
// Safety gate: read actions flow freely; write actions need explicit approval;
// handback mode pauses ALL dispatch so Doug (the human) is in control.
const READ_ACTIONS = new Set(['tabs.list','page.read','screenshot','status','garden.score']);
const WRITE_ACTIONS = new Set(['tab.open','tab.close','tab.navigate','page.click','page.type','page.scroll']);
const CONTROL_ACTIONS = new Set(['handback','takeover','pause','approve','deny']);
function classify(action){
  if(READ_ACTIONS.has(action)) return 'read';
  if(WRITE_ACTIONS.has(action)) return 'write';
  if(CONTROL_ACTIONS.has(action)) return 'control';
  return 'unknown';
}
// Claude's flaw, fixed wave59: an approved click must be bound to the
// exact page Doug/agent saw when approving. If the page changed while
// deciding, the click must NOT land on an identical button elsewhere.
function checkPageBinding(expectedUrl, actualUrl){
  if(!expectedUrl) return {ok:false,error:'page_binding_required',
    hint:'page.click/page.type need args.expected_url (the page read before approval).'};
  if(!/^https?:\/\//i.test(expectedUrl)) return {ok:false,error:'only_http_https_urls'};
  if(actualUrl!==undefined && actualUrl!==expectedUrl)
    return {ok:false,error:'page_changed_since_approval',expected:expectedUrl,actual:actualUrl};
  return {ok:true};
}
function checkCommand(cmd, state){
  const kind = classify(cmd && cmd.action);
  if(kind==='unknown') return {ok:false,error:'unknown_action',action:cmd&&cmd.action};
  if(state && state.mode==='handback' && kind!=='control')
    return {ok:false,error:'handback_active',hint:'Human has control. Send takeover to resume agent control.'};
  if(kind==='write' && cmd.approve!==true)
    return {ok:false,error:'approval_required',hint:'Write actions need approve:true (Doug approves posts/purchases/sends).'};
  // Never let a page command smuggle credentials/secrets through args.
  const blob = JSON.stringify(cmd.args||{});
  if(/(password|api[_-]?key|secret|seed phrase|private[_-]?key)\s*[:=]/i.test(blob))
    return {ok:false,error:'secret_in_args_refused'};
  if(cmd.action==='page.click'||cmd.action==='page.type'){
    const bind=checkPageBinding((cmd.args||{}).expected_url);
    if(!bind.ok) return bind;
  }
  if(cmd.action==='tab.open'||cmd.action==='tab.navigate'){
    const url=(cmd.args||{}).url||'';
    if(!/^https?:\/\//i.test(url)) return {ok:false,error:'only_http_https_urls'};
  }
  return {ok:true,kind};
}
module.exports={READ_ACTIONS,WRITE_ACTIONS,CONTROL_ACTIONS,classify,checkCommand,checkPageBinding};
