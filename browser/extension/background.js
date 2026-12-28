'use strict';
// Service worker: polls the localhost bridge, executes approved commands,
// posts results. Handback mode (bridge-side or popup) pauses everything.
const DEFAULTS={bridge:'http://127.0.0.1:8765',token:'wally-local-dev',paused:false};
async function cfg(){return {...DEFAULTS,...(await chrome.storage.local.get(Object.keys(DEFAULTS)))};}
async function api(path,opts={}){
  const c=await cfg();
  const r=await fetch(c.bridge+path,{...opts,headers:{'content-type':'application/json','x-wally-token':c.token}});
  return r.json();
}
async function activeTab(){const [t]=await chrome.tabs.query({active:true,currentWindow:true});return t;}
async function sendToTab(kind,extra={}){
  const t=await activeTab(); if(!t) return {ok:false,error:'no_active_tab'};
  try{return await chrome.tabs.sendMessage(t.id,{kind,...extra});}
  catch(e){
    // Tab may predate extension install/load (no content script yet).
    // Inject once and retry; content.js guards against double-listeners.
    try{
      await chrome.scripting.executeScript({target:{tabId:t.id},files:['content.js']});
      return await chrome.tabs.sendMessage(t.id,{kind,...extra});
    }catch(e2){return {ok:false,error:'content_script_unreachable:'+String(e2&&e2.message||e2)};}
  }
}
async function execute(cmd){
  const a=cmd.args||{};
  switch(cmd.action){
    case 'tabs.list':{const tabs=await chrome.tabs.query({});
      return {ok:true,data:tabs.map(t=>({id:t.id,title:t.title,url:t.url,active:t.active}))};}
    case 'tab.open':{const t=await chrome.tabs.create({url:a.url});return {ok:true,data:{id:t.id,url:t.url}};}
    case 'tab.close':{await chrome.tabs.remove(a.id);return {ok:true,data:{closed:a.id}};}
    case 'tab.navigate':{const t=await activeTab();await chrome.tabs.update(t.id,{url:a.url});return {ok:true,data:{url:a.url}};}
    case 'page.read': return sendToTab('read');
    case 'page.click': return sendToTab('click',{text:a.text,expected_url:a.expected_url});
    case 'page.type': return sendToTab('type',{text:a.text,expected_url:a.expected_url});
    case 'page.scroll': return sendToTab('scroll',{dy:a.dy});
    case 'screenshot':{const t=await activeTab();
      const dataUrl=await chrome.tabs.captureVisibleTab(t.windowId,{format:'png'});
      return {ok:true,data:{bytes:dataUrl.length,note:'dataUrl withheld from bridge log; length only'}};}
    case 'garden.score':{const tabs=await chrome.tabs.query({});
      const stale=tabs.filter(t=>!t.active).length;
      return {ok:true,data:{tabs:tabs.length,inactive:stale,score:Math.max(0,100-stale*4)}};}
    default: return {ok:false,error:'unhandled:'+cmd.action};
  }
}
let polling=false;
async function pollOnce(){
  const c=await cfg(); if(c.paused) return;
  const r=await api('/poll').catch(()=>null); if(!r||r.paused||r.empty||!r.command) return;
  let result; try{result=await execute(r.command);}catch(e){result={ok:false,error:String(e&&e.message||e)};}
  await api('/result',{method:'POST',body:JSON.stringify({id:r.command.id,...result})}).catch(()=>{});
}
async function loop(){if(polling)return;polling=true;
  while(true){try{await pollOnce();}catch{} await new Promise(s=>setTimeout(s,700));}}
chrome.runtime.onInstalled.addListener(loop);
chrome.runtime.onStartup.addListener(loop);
chrome.alarms.create('wally-poll',{periodInMinutes:0.5});
chrome.alarms.onAlarm.addListener(loop);
loop();
