'use strict';const $=id=>document.getElementById(id);
async function cfg(){return{bridge:'http://127.0.0.1:8765',token:'wally-local-dev',...(await chrome.storage.local.get(['bridge','token']))};}
async function api(p,b){const c=await cfg();const r=await fetch(c.bridge+p,{method:b?'POST':'GET',headers:{'content-type':'application/json','x-wally-token':c.token},body:b?JSON.stringify(b):undefined});return r.json();}
function li(ul,text){const e=document.createElement('li');e.textContent=text;ul.appendChild(e);}
async function refresh(){try{const j=await api('/status');$('status').textContent=`${j.lease.status} · gen ${j.lease.generation} · queued ${j.queued}`;
 $('log').replaceChildren();(j.audit||[]).slice(-8).forEach(a=>li($('log'),`${a.event} (gen ${a.generation})`));}
 catch{$('status').textContent='bridge offline — npm start';}}
$('handback').onclick=async()=>{await chrome.storage.local.set({paused:true});await api('/command',{action:'handback'}).catch(()=>{});refresh();};
$('resume').onclick=async()=>{await chrome.storage.local.set({paused:false});await api('/command',{action:'takeover'}).catch(()=>{});refresh();};
$('pause').onclick=async()=>{await api('/command',{action:'pause'}).catch(()=>{});refresh();};
document.querySelectorAll('[data-preset]').forEach(b=>b.onclick=async()=>{const j=await api('/plan',{intent:b.dataset.preset});
 $('plan').replaceChildren();(j.steps||[]).forEach(s=>li($('plan'),s.action));});
refresh();
