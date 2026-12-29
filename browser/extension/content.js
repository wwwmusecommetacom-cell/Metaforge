'use strict';
// Page reader + actor. Runs only when the background worker asks (agent
// command) — no passive collection, nothing leaves the machine except to
// the localhost bridge the user configured.
function readPage(){
  const text=(document.body?document.body.innerText:'').replace(/\s+/g,' ').slice(0,8000);
  const links=[...document.querySelectorAll('a[href]')].slice(0,50).map(a=>({text:(a.innerText||'').trim().slice(0,80),href:a.href}));
  const buttons=[...document.querySelectorAll('button,[role=button],input[type=submit]')].slice(0,50)
    .map(b=>({text:(b.innerText||b.value||'').trim().slice(0,80)}));
  return {url:location.href,title:document.title,text,links,buttons};
}
function findByText(text){
  const t=String(text||'').toLowerCase();
  return [...document.querySelectorAll('a,button,[role=button],input[type=submit]')]
    .find(el=>(el.innerText||el.value||'').trim().toLowerCase().includes(t));
}
if(!globalThis.__wallyContentLoaded){globalThis.__wallyContentLoaded=true;
chrome.runtime.onMessage.addListener((msg,_sender,sendResponse)=>{
  try{
    // Wave59 page binding: approved click/type only on the approved page.
    if((msg.kind==='click'||msg.kind==='type')&&msg.expected_url!==location.href){
      sendResponse({ok:false,error:'page_changed_since_approval',
        expected:msg.expected_url||null,actual:location.href});return true;
    }
    if(msg.kind==='read'){sendResponse({ok:true,data:readPage()});}
    else if(msg.kind==='click'){const el=findByText(msg.text);
      if(!el) sendResponse({ok:false,error:'not_found:'+msg.text});
      else {el.click();sendResponse({ok:true,data:{clicked:(el.innerText||el.value||'').trim().slice(0,80)}});}}
    else if(msg.kind==='type'){const el=document.activeElement;
      if(!el||!('value'in el)) sendResponse({ok:false,error:'no_focused_input'});
      else {el.focus();document.execCommand('insertText',false,msg.text);sendResponse({ok:true,data:{typed:msg.text.length}});}}
    else if(msg.kind==='scroll'){window.scrollBy(0,msg.dy||600);sendResponse({ok:true,data:{y:window.scrollY}});}
    else sendResponse({ok:false,error:'unknown_kind'});
  }catch(e){sendResponse({ok:false,error:String(e&&e.message||e)});}
  return true;
});
}
