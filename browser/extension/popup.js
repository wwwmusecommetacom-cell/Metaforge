'use strict';
// textContent only — never innerHTML with page/tab data (fixes the
// Focus Garden popup injection bug found in the 2026-12-27 audit).
const $=id=>document.getElementById(id);
async function cfg(){return {bridge:'http://127.0.0.1:8765',token:'wally-local-dev',paused:false,
  ...(await chrome.storage.local.get(['bridge','token','paused']))};}
async function refresh(){
  const c=await cfg(); $('token').value=c.token;
  try{const r=await fetch(c.bridge+'/status',{headers:{'x-wally-token':c.token}});
    const j=await r.json();
    $('status').textContent=`bridge: ${j.mode} mode, queued ${j.queued}, extension seen ${j.extensionSeen||'never'}${c.paused?' (popup paused)':''}`;
  }catch{$('status').textContent='bridge offline — start: npm start in wally-ai-browser';}
}
$('handback').onclick=async()=>{const c=await cfg();
  await chrome.storage.local.set({paused:true});
  await fetch(c.bridge+'/command',{method:'POST',headers:{'content-type':'application/json','x-wally-token':c.token},
    body:JSON.stringify({action:'handback'})}).catch(()=>{});
  refresh();};
$('resume').onclick=async()=>{const c=await cfg();
  await chrome.storage.local.set({paused:false});
  await fetch(c.bridge+'/command',{method:'POST',headers:{'content-type':'application/json','x-wally-token':c.token},
    body:JSON.stringify({action:'takeover'})}).catch(()=>{});
  refresh();};
$('save').onclick=async()=>{await chrome.storage.local.set({token:$('token').value.trim()});refresh();};
refresh();
