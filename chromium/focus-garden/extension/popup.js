(async()=>{
  const tabs=await chrome.tabs.query({});
  const now=Date.now();
  const mapped=tabs.map(t=>({id:t.id,title:t.title,url:t.url,lastAccessed:t.lastAccessed,pinned:t.pinned,active:t.active,weeds:0}));
  const s=FocusGarden.gardenScore(mapped,now);
  document.getElementById('score').textContent=`Garden score ${s.score}/100 — ${s.label}`;
  document.getElementById('tabs').innerHTML=mapped.slice(0,12).map(t=>{
    const h=FocusGarden.plantHealth(t,now);
    return `<div class="tab">${h.stage} <b>${(t.title||t.url||'tab').slice(0,42)}</b><br><small>${h.health}/100 · ${h.ageMin}m · ${h.action}</small></div>`;
  }).join('');
  const plan=FocusGarden.focusPlan(mapped,now);
  document.getElementById('plan').textContent=`${FocusGarden.season(now)} · Plan: ${plan.steps.join(' · ')} · ~${plan.minutesSaved} min saved`;
  document.getElementById('badges').textContent=FocusGarden.achievements({score:s.score,snoozed:plan.snooze}).join(' ');
  document.getElementById('export').onclick=async()=>{const {journal=[]}=await chrome.storage.local.get('journal');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([FocusGarden.exportJournal(journal)],{type:'application/json'}));a.download='focus-garden-journal.json';a.click()};
  document.getElementById('snooze').onclick=async()=>{
    for(const c of FocusGarden.snoozeCandidates(mapped,now)) await chrome.tabs.discard(c.id).catch(()=>{});
    location.reload();
  };
})();
