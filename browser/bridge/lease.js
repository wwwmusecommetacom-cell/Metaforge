'use strict';
// Copilot control lease + Claude epoch controller, merged.
// Single owner, generation counter: Doug takeover always wins and
// invalidates queued/pending assistant work. States per Copilot plan.
const RISKY=/\b(send|buy|pay|order|checkout|purchase|delete|remove|submit|confirm|post|publish|subscribe|transfer|cancel|accept|agree|sign|log ?out)\b/i;
const clickNeedsApproval=el=>!(el&&el.tag==='a'&&/^https?:/.test(el.href||'')&&!RISKY.test(`${el.label||el.text||''} ${el.href||''}`));
class Lease{
  constructor(){this.owner='human';this.paused=false;this.generation=0;this.pending=new Map();this.nextId=1;this.audit=[];}
  state(){return{owner:this.owner,paused:this.paused,generation:this.generation,
    status:this.owner==='human'?'HUMAN_ACTIVE':this.paused?'PAUSED':this.pending.size?'APPROVAL_REQUIRED':'ASSISTANT_ACTIVE',
    approvals:[...this.pending].map(([id,p])=>({id,text:p.text}))};}
  log(event,detail){this.audit.push({at:new Date().toISOString(),event,detail:String(detail||'').slice(0,120),generation:this.generation});if(this.audit.length>500)this.audit.shift();}
  _change(patch,event){Object.assign(this,patch);this.generation++;
    for(const p of this.pending.values())p.resolve(false);this.pending.clear();this.log(event);}
  handback(){this._change({owner:'agent',paused:false},'handback_to_agent');} // Doug hands to agent
  takeover(){this._change({owner:'human'},'human_takeover');}               // Doug takes control
  pause(v){this._change({paused:v===undefined?!this.paused:!!v},'pause');}
  ticket(){if(this.owner!=='agent')throw new Error('human_in_control');if(this.paused)throw new Error('paused');return this.generation;}
  check(t){if(t!==this.generation)throw new Error('stale_generation_control_changed');}
  approve(text){this.ticket();return new Promise(resolve=>{this.pending.set(this.nextId++,{text,resolve});this.log('approval_requested',text);});}
  decide(id,ok){const p=this.pending.get(id);if(!p)return false;this.pending.delete(id);p.resolve(ok===true);this.log(ok?'approved':'denied',p.text);return true;}
}
module.exports={Lease,RISKY,clickNeedsApproval};
