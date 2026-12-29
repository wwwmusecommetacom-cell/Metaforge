'use strict';
// Deterministic local planner (no key, no network). Optional LLM brains
// (Ollama local / Ember via env key) can replace plan() later; the command
// vocabulary and safety gate stay the same.
function plan(intent){
  const s=String(intent||'').trim(); const low=s.toLowerCase();
  const url=(s.match(/https?:\/\/[^\s]+/)||[])[0];
  if(/\b(hand ?back|you take over|your turn|pause)\b/.test(low)) return [{action:'handback',args:{}}];
  if(/\b(take over|resume|your control|go ahead)\b/.test(low)) return [{action:'takeover',args:{}}];
  if(url && /\b(open|go|visit|navigate)\b/.test(low)) return [{action:'tab.open',args:{url},approve:true},{action:'page.read',args:{}}];
  if(/\b(list|show).*\btabs?\b/.test(low)||low==='tabs') return [{action:'tabs.list',args:{}}];
  if(/\b(read|summarize|what.*page|look)\b/.test(low)) return [{action:'page.read',args:{}}];
  if(/\bscreenshot\b/.test(low)) return [{action:'screenshot',args:{}}];
  if(/\bgarden\b/.test(low)) return [{action:'garden.score',args:{}}];
  const click=low.match(/click\s+(.+)/); if(click) return [{action:'page.click',args:{text:click[1].trim()},approve:true}];
  const type=low.match(/type\s+"([^"]+)"/); if(type) return [{action:'page.type',args:{text:type[1]},approve:true}];
  return [{action:'page.read',args:{},note:'fallback: read page first, then decide'}];
}
module.exports={plan};
