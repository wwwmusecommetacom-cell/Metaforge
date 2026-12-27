// Focus Garden — Privacy Witness core logic (pure, testable, local-only)
// Tabs are plants. Trackers are weeds. Stale tabs wilt. Closing/snoozing waters.
// Every claim is graded: proven (observed request), reported (list match), belief (heuristic).
(function (root) {
  'use strict';
  const TRACKER_HINTS = ['doubleclick','googlesyndication','facebook.net/tr','analytics','tracker','pixel','beacon','hotjar','mixpanel','segment.io','amplitude'];
  function gradeRequest(url, lists) {
    const u = String(url||'').toLowerCase();
    if (lists && lists.proven && lists.proven.some(d=>u.includes(d))) return {grade:'proven', reason:'observed blocklist domain'};
    if (TRACKER_HINTS.some(h=>u.includes(h))) return {grade:'reported', reason:'known tracker pattern'};
    if (/[?&](utm_[a-z]+|fbclid|gclid|msclkid)=/.test(u)) return {grade:'belief', reason:'campaign identifier heuristic'};
    return {grade:'clean', reason:'no signal'};
  }
  function plantHealth(tab, now) {
    const ageMin = Math.max(0,(now-(tab.lastAccessed||now))/60000);
    const weeds = tab.weeds||0;
    let health = 100 - Math.min(70, ageMin/3) - Math.min(40, weeds*8);
    if (tab.pinned) health += 10;
    health = Math.max(0, Math.min(100, Math.round(health)));
    const stage = health>=80?'blooming 🌸':health>=55?'growing 🌱':health>=30?'wilting 🥀':'dormant 🍂';
    return {health, stage, ageMin:Math.round(ageMin), action: health<30?'snooze or close to water garden':weeds>2?'pull weeds (block trackers)':'enjoy'};
  }
  function gardenScore(tabs, now) {
    if (!tabs.length) return {score:100, label:'empty garden, plant a tab 🌱'};
    const avg = tabs.reduce((s,t)=>s+plantHealth(t,now).health,0)/tabs.length;
    const score = Math.round(avg);
    return {score, label: score>=80?'thriving garden 🌸':score>=55?'healthy garden 🌱':score>=30?'needs water 💧':'overgrown — snooze dormant tabs 🍂'};
  }
  function witnessEntry(tab, req, now) {
    const g = gradeRequest(req.url, req.lists);
    return {ts:new Date(now).toISOString(), host:(()=>{try{return new URL(tab.url).host}catch{return 'unknown'}})(),
      grade:g.grade, reason:g.reason, trackerHost:(()=>{try{return new URL(req.url).host}catch{return 'unknown'}})(),
      note:'local only, never uploaded'};
  }
  function snoozeCandidates(tabs, now, limit=10) {
    return tabs.filter(t=>!t.pinned && !t.active)
      .map(t=>({id:t.id,title:t.title||t.url, ...plantHealth(t,now)}))
      .filter(t=>t.health<35).sort((a,b)=>a.health-b.health).slice(0,limit);
  }
  function duplicates(tabs){const seen={},dups=[];for(const t of tabs){try{const u=new URL(t.url);u.hash='';const k=u.toString();if(seen[k])dups.push({id:t.id,duplicateOf:seen[k],url:k});else seen[k]=t.id}catch{}}return dups}
  function weedSummary(journal){const c={proven:0,reported:0,belief:0,clean:0,hosts:{}};for(const e of journal||[]){c[e.grade]=(c[e.grade]||0)+1;if(e.trackerHost)c.hosts[e.trackerHost]=(c.hosts[e.trackerHost]||0)+1}c.topWeeds=Object.entries(c.hosts).sort((a,b)=>b[1]-a[1]).slice(0,5).map(([host,count])=>({host,count}));delete c.hosts;return c}
  function achievements(stats){const a=[];if((stats.snoozed||0)>=1)a.push('First Watering 💧');if((stats.snoozed||0)>=10)a.push('Garden Keeper 🌿');if((stats.score||0)>=90)a.push('Thriving Garden 🌸');if((stats.weedsPulled||0)>=25)a.push('Weed Warrior 🧤');if((stats.streakDays||0)>=7)a.push('Seven-Day Gardener ☀️');return a}
  function season(now){const m=new Date(now).getMonth();return ['Winter ❄️','Winter ❄️','Spring 🌷','Spring 🌷','Spring 🌷','Summer ☀️','Summer ☀️','Summer ☀️','Autumn 🍁','Autumn 🍁','Autumn 🍁','Winter ❄️'][m]}
  function focusPlan(tabs,now){const c=snoozeCandidates(tabs,now,20);const d=duplicates(tabs);return {snooze:c.length,duplicates:d.length,minutesSaved:Math.round(c.length*0.5+d.length*0.25),steps:[c.length?`Snooze ${c.length} dormant tabs 🍂`:'No dormant tabs',d.length?`Close ${d.length} duplicates ♻️`:'No duplicates','Enjoy thriving garden 🌸']}}
  function exportJournal(journal){return JSON.stringify({exported:new Date().toISOString(),note:'Focus Garden local journal, grades proven/reported/belief, never uploaded by extension',entries:(journal||[]).slice(-500)},null,2)}
  const api={gradeRequest,plantHealth,gardenScore,witnessEntry,snoozeCandidates,duplicates,weedSummary,achievements,season,focusPlan,exportJournal,TRACKER_HINTS};
  if (typeof module!=='undefined') module.exports=api; else root.FocusGarden=api;
})(typeof self!=='undefined'?self:this);
