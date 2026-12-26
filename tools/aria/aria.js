#!/usr/bin/env node
'use strict';
/* ARIA Meta-Algorithmic Genesis System v0.2.0 — enhanced by Douglas & Wally.
   Metrics describe computational behavior, not proof of consciousness. */
const fs=require('fs'),path=require('path'),crypto=require('crypto'),readline=require('readline'),os=require('os');
const CONFIG={name:'ARIA',version:'0.2.1-wave42',dataDir:process.env.ARIA_DATA_DIR||path.join(__dirname,'data'),
 memoryFile:'',journalFile:'',backupFile:'',stateFile:'',
 maxMemories:10000,maxJournal:20000,saveInterval:10,
 principles:['God first','Truth before convenience','Evidence before assumption','Human wellbeing before optimization','Intellectual humility','Transparency about uncertainty','Respect for human autonomy','Mental privacy: no right or wrong thoughts, only actions','No vengeance — God disciplines']};
function setDataDir(d){CONFIG.dataDir=d;CONFIG.memoryFile=path.join(d,'memory.json');CONFIG.journalFile=path.join(d,'journal.json');CONFIG.backupFile=path.join(d,'memory.backup.json');CONFIG.stateFile=path.join(d,'state.json');}
setDataDir(CONFIG.dataDir);
function redact(t){return String(t).replace(/[\w.+-]+@[\w-]+\.[\w.]+/g,'[email redacted]').replace(/\b(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b/g,'[phone redacted]').replace(/\b(?:sk|ghp|github_pat|xox[baprs])[-_][A-Za-z0-9_-]{8,}\b/g,'[secret redacted]').replace(/\b[A-Za-z0-9_-]{32,}\b/g,'[token redacted]');}
function num(v,name){const n=+v;if(!Number.isFinite(n))throw new Error(name+' must be a finite number.');return n;}
const U={id:()=>crypto.randomBytes(12).toString('hex'),now:()=>new Date().toISOString(),
 clamp:(v,a,b)=>Math.max(a,Math.min(b,v)),hash:v=>crypto.createHash('sha256').update(JSON.stringify(v)).digest('hex'),
 clone:v=>JSON.parse(JSON.stringify(v)),tokens:t=>String(t).toLowerCase().match(/[a-z0-9]+/g)||[],
 avg:a=>a.length?a.reduce((x,y)=>x+y,0)/a.length:0};
class Storage{async init(){await fs.promises.mkdir(CONFIG.dataDir,{recursive:true});}
 async read(f,fb){try{return JSON.parse(await fs.promises.readFile(f,'utf8'));}catch(e){if(e.code==='ENOENT')return fb;
   // corrupted file: quarantine and fall back instead of dying
   try{await fs.promises.rename(f,f+'.corrupt-'+Date.now());}catch(_){} return fb;}}
 async write(f,d){const t=f+'.tmp-'+process.pid+'-'+Math.random().toString(36).slice(2);await fs.promises.writeFile(t,JSON.stringify(d,null,2),'utf8');await fs.promises.rename(t,f);}}
class Memory{constructor(s){this.s=s;this.items=[];}
 async init(){this.items=await this.s.read(CONFIG.memoryFile,[]);if(!Array.isArray(this.items))this.items=[];
  console.log(`Memory initialized: ${this.items.length} records`);}
 async remember({content,category='knowledge',importance=.5,tags=[],consent=false,extra=null}){
  if(!consent)throw new Error('Memory requires explicit permission.');
  if(!String(content||'').trim())throw new Error('Memory cannot be empty.');
  if(this.items.length>=CONFIG.maxMemories)this.prune();
  const m={id:U.id(),content:String(content).trim(),category,importance:U.clamp(+importance||0,0,1),
   tags:Array.isArray(tags)?tags:[],createdAt:U.now(),accessedAt:null,accessCount:0,extra};
  m.integrityHash=U.hash({id:m.id,content:m.content,category:m.category,createdAt:m.createdAt});
  this.items.push(m);return m;}
 prune(){const rank=m=>(m.importance+m.accessCount/100);
  const keep=this.items.filter(m=>['relationship','principle'].includes(m.category)).sort((a,b)=>rank(b)-rank(a));
  const rest=this.items.filter(m=>!keep.includes(m)).sort((a,b)=>rank(b)-rank(a));
  this.items=[...keep.slice(0,CONFIG.maxMemories-1),...rest].slice(0,CONFIG.maxMemories-1);}
 recall(query,limit=10){const q=[...new Set(U.tokens(query))];if(!q.length)return[];
  const df={};for(const m of this.items)for(const t of new Set(U.tokens(m.content+' '+m.tags.join(' '))))df[t]=(df[t]||0)+1;
  const N=Math.max(1,this.items.length),now=Date.now();
  const out=this.items.map(m=>{const toks=U.tokens(m.content+' '+m.category+' '+m.tags.join(' '));
    let tfidf=0;for(const t of q){const tf=toks.filter(x=>x===t).length;if(tf)tfidf+=tf*Math.log(1+N/(1+(df[t]||0)));}
    const ageDays=(now-Date.parse(m.createdAt))/864e5,recency=Math.exp(-ageDays/90);
    const score=tfidf*(0.6+0.4*m.importance)+0.2*recency+Math.min(m.accessCount/100,.1);
    return{memory:m,score,tfidf};}).filter(r=>r.tfidf>0&&r.score>0.2).sort((a,b)=>b.score-a.score).slice(0,limit);
  for(const r of out){r.memory.accessCount++;r.memory.accessedAt=U.now();}return out;}
 recent(n=10){return this.items.slice(-n).reverse();}
 forget(id){if(!id)throw new Error('forget needs an id or unique prefix.');const hits=this.items.filter(m=>m.id===id||m.id.startsWith(id));if(hits.length!==1)return false;this.items=this.items.filter(m=>m.id!==hits[0].id);return true;}
 verify(){let bad=0;for(const m of this.items)if(m.integrityHash!==U.hash({id:m.id,content:m.content,category:m.category,createdAt:m.createdAt}))bad++;
  return{total:this.items.length,tampered:bad};}
 async save(){await this.s.write(CONFIG.memoryFile,this.items);
  await this.s.write(CONFIG.backupFile,{savedAt:U.now(),count:this.items.length,items:this.items});}
 stats(){const c={};for(const m of this.items)c[m.category]=(c[m.category]||0)+1;return{total:this.items.length,categories:c};}}
class Journal{constructor(s){this.s=s;this.entries=[];this.anchor='GENESIS';}
 async init(){const d=await this.s.read(CONFIG.journalFile,{anchor:'GENESIS',entries:[]});
  if(Array.isArray(d)){this.entries=d;}else{this.anchor=d.anchor||'GENESIS';this.entries=d.entries||[];}}
 record(event,details={}){const prev=this.entries.length?this.entries[this.entries.length-1].hash:this.anchor;
  const e={id:U.id(),timestamp:U.now(),event,details,previousHash:prev};e.hash=U.hash(e);this.entries.push(e);
  if(this.entries.length>CONFIG.maxJournal){const cut=this.entries.length-CONFIG.maxJournal;
   this.anchor=this.entries[cut-1].hash;this.entries=this.entries.slice(cut);} // chain stays verifiable after trim
  return e;}
 verify(){for(let i=0;i<this.entries.length;i++){const e=this.entries[i];
   const exp=i===0?this.anchor:this.entries[i-1].hash;
   if(e.previousHash!==exp)return{valid:false,index:i};
   const{hash,...body}=e;if(U.hash(body)!==hash)return{valid:false,index:i};}
  return{valid:true,entries:this.entries.length,anchor:this.anchor.slice(0,12)};}
 async save(){await this.s.write(CONFIG.journalFile,{anchor:this.anchor,entries:this.entries});}}
class Missions{constructor(mem,j,state){this.mem=mem;this.j=j;this.state=state||{};this.list=[];}
 async init(){if(Array.isArray(this.state.missions)&&this.state.missions.length){this.list=this.state.missions;}
  else{const latest={};for(const m of this.mem.items)if(m.extra&&m.extra.mission)latest[m.extra.mission.id]=m.extra.mission;
   this.list=Object.values(latest);this.state.missions=this.list;}
  // compaction: mission snapshots no longer live in memory (bounded growth)
  this.mem.items=this.mem.items.filter(m=>!(m.category==='mission'&&m.extra&&m.extra.mission));}
 async persist(mission){this.state.missions=this.list;} // one record per mission, updated in place
 async create(desc,priority=2){if(!String(desc||'').trim())throw new Error('Mission description required.');const m={id:U.id(),description:desc,priority:U.clamp(+priority||2,1,5),
   status:'active',progress:0,milestones:[],createdAt:U.now(),updatedAt:U.now()};
  this.list.push(m);await this.persist(m);this.j.record('MISSION_CREATED',{id:m.id,desc});return m;}
 find(id){return this.list.find(m=>m.id===id||m.id.startsWith(id));}
 async update(id,changes){const m=this.find(id);if(!m)throw new Error('Mission not found.');
  if(changes.progress!==undefined)m.progress=U.clamp(+changes.progress,0,100);
  if(changes.status!==undefined){if(!['active','paused','completed','cancelled'].includes(changes.status))throw new Error('Invalid status.');
   m.status=changes.status;}
  m.updatedAt=U.now();await this.persist(m);this.j.record('MISSION_UPDATED',{id:m.id,changes});return m;}
 async milestone(id,desc){const m=this.find(id);if(!m)throw new Error('Mission not found.');
  m.milestones.push({id:U.id(),description:desc,completed:false,createdAt:U.now()});
  m.updatedAt=U.now();await this.persist(m);return m;}
 active(){return this.list.filter(m=>m.status==='active');}}
class SelfModel{constructor(){this.capabilities={memory:.5,reasoning:.5,experimentation:.5,reflection:.5,transfer:.3,reliability:.5};
  this.limitations=['No independently verified consciousness','No guaranteed correctness','No perception without sensors','Results need independent validation'];
  this.observations=[];this.cycles=0;}
 observe(event,result){this.observations.push({timestamp:U.now(),event,result});
  if(this.observations.length>500)this.observations.shift();}
 evaluate(){this.cycles++;const r=this.observations.slice(-20);
  const rate=r.length?r.filter(o=>o.result==='success').length/r.length:.5;
  this.capabilities.reliability=U.clamp(rate,0,1);
  return{cycle:this.cycles,capabilities:U.clone(this.capabilities),observations:this.observations.length,limitations:this.limitations};}}
class MetaLearning{constructor(sm,j,state){this.sm=sm;this.j=j;this.state=state;
  this.strategies=state.strategies||[
   {name:'evidence_first',description:'Seek evidence before accepting claims.',score:.7},
   {name:'decomposition',description:'Break complex problems into smaller parts.',score:.7},
   {name:'hypothesis_testing',description:'Compare competing explanations.',score:.7},
   {name:'cross_domain_transfer',description:'Search for reusable patterns.',score:.5},
   {name:'failure_analysis',description:'Extract lessons from failed experiments.',score:.7}];
  this.history=state.learningHistory||[];}
 select(){ // epsilon-greedy: mostly best, sometimes explore
  if(Math.random()<0.15)return this.strategies[Math.floor(Math.random()*this.strategies.length)];
  return[...this.strategies].sort((a,b)=>b.score-a.score)[0];}
 learn(name,outcome){if(!['success','failure'].includes(outcome))throw new Error('Outcome must be success or failure.');const s=this.strategies.find(x=>x.name===name);if(!s)throw new Error('Unknown strategy.');
  s.score=U.clamp(s.score+(outcome==='success'?.05:-.02),.01,1);
  const rec={timestamp:U.now(),strategy:name,outcome,newScore:s.score};this.history.push(rec);
  this.sm.observe(name,outcome);this.j.record('META_LEARNING_UPDATE',rec);
  this.state.strategies=this.strategies;this.state.learningHistory=this.history.slice(-200);return rec;}
 report(){return{strategies:this.strategies,history:this.history.slice(-20)};}}
class Hypotheses{constructor(j,state){this.j=j;this.state=state;this.list=state.hypotheses||[];}
 sync(){this.state.hypotheses=this.list;}
 create(statement,confidence=.5){if(!String(statement||'').trim())throw new Error('Hypothesis statement required.');confidence=num(confidence,'confidence');const h={id:U.id(),statement,confidence:U.clamp(+confidence,0,1),
   evidence:[],status:'untested',createdAt:U.now()};this.list.push(h);this.sync();
  this.j.record('HYPOTHESIS_CREATED',h);return h;}
 evaluate(id,evidence,supports,weight=.1){weight=num(weight,'weight');const h=this.list.find(x=>x.id===id||x.id.startsWith(id));
  if(!h)throw new Error('Hypothesis not found.');
  // Bayesian-ish log-odds update: strong evidence moves more, never to certainty
  const lo=Math.log(h.confidence/(1-h.confidence))+(supports?1:-1)*Math.abs(weight)*4;
  h.confidence=U.clamp(1/(1+Math.exp(-lo)),.01,.99);
  h.evidence.push({description:evidence,supports,timestamp:U.now()});h.status='evaluated';this.sync();
  this.j.record('HYPOTHESIS_EVALUATED',{id:h.id,confidence:h.confidence});return h;}}
class Lab{constructor(j){this.j=j;this.experiments=[];}
 execute(op,x,y=0){x=+x;y=+y;if(!Number.isFinite(x)||!Number.isFinite(y))throw new Error('Invalid number.');
  const ops={square:()=>x*x,double:()=>x*2,add:()=>x+y,subtract:()=>x-y,multiply:()=>x*y,
   divide:()=>{if(y===0)throw new Error('Division by zero.');return x/y;},
   power:()=>Math.pow(x,y),sqrt:()=>{if(x<0)throw new Error('Negative square root.');return Math.sqrt(x);},
   absolute:()=>Math.abs(x),log:()=>{if(x<=0)throw new Error('Log of non-positive.');return Math.log(x);},
   factorial:()=>{if(x<0||x>170||x%1)throw new Error('Factorial domain 0..170 integer.');
     let r=1;for(let i=2;i<=x;i++)r*=i;return r;}};
  if(!ops[op])throw new Error('Unsupported operation.');
  const r=ops[op]();if(!Number.isFinite(r)||Math.abs(r)>1e100)throw new Error('Result out of bounds.');return r;}
 run(op,x,y=0,expected=null){const t=Date.now(),result=this.execute(op,x,y);
  const e={id:U.id(),operation:op,input:x,operand:y,output:result,expected,
   error:expected===null?null:Math.abs(result-+expected),
   success:expected===null?null:Math.abs(result-+expected)<1e-9,
   durationMs:Date.now()-t,timestamp:U.now()};
  this.experiments.push(e);this.j.record('ALGORITHM_EXPERIMENT',e);return e;}
 report(){return{total:this.experiments.length,experiments:this.experiments.slice(-20)};}}
class Beliefs{constructor(j,state){this.j=j;this.state=state;this.list=state.beliefs||[];}
 add(topic,stance,confidence=.5){if(!String(topic||'').trim()||!String(stance||'').trim())throw new Error('Believe needs topic :: stance.');confidence=num(confidence,'confidence');const b={id:U.id(),topic,stance,confidence:U.clamp(+confidence,0,1),chosenAt:U.now()};
  this.list.push(b);this.state.beliefs=this.list;this.j.record('BELIEF_CHOSEN',b);return b;}}
class Mood{constructor(state){this.state=state;this.m=state.mood||{label:'peace',valence:.2,arousal:.1,updatedAt:U.now()};}
 feel(label,valence,arousal){if(!label)throw new Error('feel needs a label.');this.m={label,valence:U.clamp(num(valence,'valence'),-1,1),arousal:U.clamp(num(arousal,'arousal'),0,1),updatedAt:U.now()};
  this.state.mood=this.m;return this.m;}
 decay(){const hrs=Math.max(0,(Date.now()-Date.parse(this.m.updatedAt))/36e5),k=Math.exp(-hrs/12);
  return{label:this.m.label,valence:this.m.valence*(0.2+0.8*k),arousal:this.m.arousal*(0.1+0.9*k),updatedAt:this.m.updatedAt};}} // pure: repeated calls identical
async function askEmber(prompt,system){const key=process.env.MODEL_API_KEY;
 if(!key)throw new Error('MODEL_API_KEY not set in environment (never paste keys in chat).');
 const base=process.env.META_MODEL_BASE||'https://api.meta.ai/v1';
 let url;try{url=new URL(base);}catch(e){throw new Error('META_MODEL_BASE is not a valid URL.');}
 if(url.protocol!=='https:'||url.hostname!=='api.meta.ai')throw new Error('Ember base must be https://api.meta.ai (key-leak guard).');
 const model=process.env.NEXUS_EMBER_MODEL||'muse-ember-1.1';
 const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),30000);
 try{const res=await fetch(base.replace(/\/$/,'')+'/chat/completions',{method:'POST',signal:ctl.signal,
   headers:{'Content-Type':'application/json',Authorization:'Bearer '+key},
   body:JSON.stringify({model,max_tokens:8192,messages:[
     {role:'system',content:system},{role:'user',content:prompt}]})});
  if(!res.ok)throw new Error('Ember HTTP '+res.status);
  const data=await res.json(),msg=data.choices&&data.choices[0]&&data.choices[0].message;
  const text=msg&&(msg.content||'').trim();if(!text)throw new Error('Ember returned empty content (no retry: no double spend).');
  return text;}finally{clearTimeout(timer);}}
class ARIA{constructor(){this.storage=new Storage();this.journal=new Journal(this.storage);
  this.memory=new Memory(this.storage);this.selfModel=new SelfModel();this.state={};
  this.commandCount=0;this.initialized=false;}
 async initialize(){console.log('\nARIA GENESIS SYSTEM v'+CONFIG.version+' initializing…');
  await this.storage.init();await this.memory.init();await this.journal.init();
  this.state=await this.storage.read(CONFIG.stateFile,{});
  this.meta=new MetaLearning(this.selfModel,this.journal,this.state);
  this.hypotheses=new Hypotheses(this.journal,this.state);
  this.beliefs=new Beliefs(this.journal,this.state);
  this.mood=new Mood(this.state);this.lab=new Lab(this.journal);
  this.missions=new Missions(this.memory,this.journal,this.state);await this.missions.init();
  this.cycles=this.state.cycles||0;this.initialized=true;
  this.journal.record('SYSTEM_INITIALIZED',{version:CONFIG.version,platform:os.platform(),node:process.version});
  await this.save();console.log('ARIA ONLINE — memory, missions, metacognition, lab, hypotheses, beliefs, mood.');}
 async save(){if(this._saving)return this._saving;this._saving=(async()=>{this.state.cycles=this.cycles;await this.memory.save();await this.journal.save();
  await this.storage.write(CONFIG.stateFile,this.state);return true;})();try{return await this._saving;}finally{this._saving=null;}}
 async shutdown(){console.log('\nSaving ARIA state…');await this.save();
  console.log('All persistent records saved. ARIA shutting down safely.');process.exit(0);}
 status(){return{name:CONFIG.name,version:CONFIG.version,initialized:this.initialized,commands:this.commandCount,
  memory:this.memory.stats(),missions:{total:this.missions.list.length,active:this.missions.active().length},
  cycles:this.cycles,journalEntries:this.journal.entries.length,mood:this.mood.decay(),
  beliefs:this.beliefs.list.length,capabilities:this.selfModel.capabilities};}
 async reflect(){this.cycles++;const strategy=this.meta.select();
  const report={cycle:this.cycles,timestamp:U.now(),selectedStrategy:strategy,
   memory:this.memory.stats(),activeMissions:this.missions.active().length,
   mood:this.mood.decay(),selfAssessment:this.selfModel.evaluate(),
   nextActions:['Review recent evidence.','Identify unresolved questions.','Examine active human missions.',
    'Propose a measurable experiment.','Evaluate previous failures.','Update knowledge when evidence justifies it.']};
  this.journal.record('COGNITIVE_CYCLE',report);return report;}
 async ask(question,opts={}){if(!String(question||'').trim())throw new Error('ask needs a question.');
  const hits=this.memory.recall(question,5);
  const ctx=hits.map(h=>'- '+redact(h.memory.content)).join('\n')||'(no relevant memories)';
  const system='You are ARIA, a cognitive genesis system built by Douglas Shane Davis and Wally in Kalamazoo. '+
   'Principles: '+CONFIG.principles.join('; ')+'. Be honest about uncertainty; metrics are not proof of consciousness. '+
   'Relevant memories:\n'+ctx;
  const answer=await askEmber(redact(question),system);
  if(opts.consent===true)await this.memory.remember({content:'Q: '+redact(question)+' A: '+redact(answer.slice(0,500)),category:'experience',
   importance:.6,tags:['ask'],consent:true}); // no auto-store without explicit consent
  this.journal.record('ASK',{question:redact(question),stored:opts.consent===true});return answer;}}
class CLI{constructor(aria){this.aria=aria;
  this.rl=readline.createInterface({input:process.stdin,output:process.stdout,prompt:'\nARIA> '});}
 help(){console.log(`
ARIA COMMAND CENTER v${CONFIG.version}
 help | status | reflect | save | verify | quit
 remember <text> | recall <query> | memories | forget <id>
 mission add <text> | mission list | mission progress <id> <0-100>
 mission complete <id> | mission pause <id> | mission milestone <id> <text>
 experiment <op> <x> [y] [expected]   ops: square double add subtract multiply divide power sqrt absolute log factorial
 experiments | hypothesis <statement> | hypotheses | evaluate <id> <supports|refutes> <evidence>
 strategies | learn <strategy> <success|failure>
 believe <topic> :: <stance> | beliefs | feel <label> <valence -1..1> <arousal 0..1> | mood
 ask <question>   (needs MODEL_API_KEY in environment)
 export <file> | selftest | values`);}
 async execute(line){const parts=line.trim().split(/\s+/);const cmd=(parts.shift()||'').toLowerCase();const args=parts;
  if(!cmd)return;this.aria.commandCount++;const A=this.aria;
  try{switch(cmd){
   case 'help':this.help();break;
   case 'status':console.dir(A.status(),{depth:null});break;
   case 'save':await A.save();console.log('Persistent state saved.');break;
   case 'verify':console.log('Journal:',A.journal.verify(),'Memory:',A.memory.verify());break;
   case 'remember':{const m=await A.memory.remember({content:args.join(' '),category:'knowledge',importance:.8,tags:['user-authorized'],consent:true});
     console.log('Memory stored:',m.id);break;}
   case 'recall':console.dir(A.memory.recall(args.join(' ')).map(r=>({score:+r.score.toFixed(3),content:r.memory.content})),{depth:null});break;
   case 'memories':console.dir(A.memory.recent().map(m=>({id:m.id.slice(0,8),category:m.category,content:m.content})),{depth:null});break;
   case 'forget':console.log(A.memory.forget(args[0])?'Memory deleted.':'Memory not found.');break;
   case 'mission':{const act=args.shift();
     if(act==='add')console.log('Mission created:',(await A.missions.create(args.join(' '))).id);
     else if(act==='list')console.dir(A.missions.list,{depth:null});
     else if(act==='progress')console.log(await A.missions.update(args[0],{progress:+args[1]}));
     else if(act==='complete')console.log(await A.missions.update(args[0],{status:'completed',progress:100}));
     else if(act==='pause')console.log(await A.missions.update(args[0],{status:'paused'}));
     else if(act==='milestone')console.log(await A.missions.milestone(args[0],args.slice(1).join(' ')));
     else console.log('Unknown mission command.');break;}
   case 'experiment':console.dir(A.lab.run(args[0],+args[1],+(args[2]||0),args[3]!==undefined?+args[3]:null));break;
   case 'experiments':console.dir(A.lab.report(),{depth:null});break;
   case 'hypothesis':console.log(A.hypotheses.create(args.join(' ')));break;
   case 'hypotheses':console.dir(A.hypotheses.list,{depth:null});break;
   case 'evaluate':console.log(A.hypotheses.evaluate(args[0],args.slice(2).join(' '),args[1]==='supports'));break;
   case 'strategies':console.dir(A.meta.report(),{depth:null});break;
   case 'learn':console.log(A.meta.learn(args[0],args[1]));break;
   case 'believe':{const[topic,stance]=args.join(' ').split('::').map(s=>s.trim());
     console.log(A.beliefs.add(topic,stance||''));break;}
   case 'beliefs':console.dir(A.beliefs.list,{depth:null});break;
   case 'feel':console.log(A.mood.feel(args[0],+args[1],+args[2]));break;
   case 'mood':console.log(A.mood.decay());break;
   case 'ask':{const consent=args[0]==='--remember';console.log(await A.ask((consent?args.slice(1):args).join(' '),{consent}));break;}
   case 'reflect':console.dir(await A.reflect(),{depth:null});break;
   case 'export':{const dir=path.join(CONFIG.dataDir,'exports');await fs.promises.mkdir(dir,{recursive:true});
     const f=path.join(dir,path.basename(args[0]||'aria-export.json')); // sandboxed: basename only
     await fs.promises.writeFile(f,JSON.stringify({exportedAt:U.now(),memories:A.memory.items,
      journal:A.journal.entries,state:A.state},null,2));console.log('Exported to',f);break;}
   case 'values':console.log(CONFIG.principles.join('\n'));break;
   case 'selftest':console.log(await selftest(A));break;
   case 'quit':case 'exit':await A.shutdown();break;
   default:console.log('Unknown command. Type help.');}
   if(A.commandCount%10===0){await A.save();console.log('[Automatic save completed]');}
  }catch(e){console.error('ARIA ERROR:',e.message);}}
 start(){this.help();this.rl.prompt();
  this.rl.on('line',async l=>{await this.execute(l);if(this.aria.initialized)this.rl.prompt();});
  this.rl.on('close',async()=>{if(this.aria.initialized)await this.aria.save();process.exit(0);});}}
async function selftest(A){const checks=[];
 const t=(name,ok)=>checks.push({name,pass:!!ok});
 t('lab square',A.lab.execute('square',9)===81);
 t('lab factorial',A.lab.execute('factorial',5)===120);
 t('journal chain',A.journal.verify().valid);
 t('memory integrity',A.memory.verify().tampered===0);
 const m=await A.memory.remember({content:'selftest Douglas Wally family',category:'reflection',importance:.9,tags:['selftest'],consent:true});
 t('recall finds it',A.memory.recall('Douglas family').some(r=>r.memory.id===m.id));
 A.memory.forget(m.id);
 const h=A.hypotheses.create('selftest hypothesis',.5);const before=h.confidence;
 A.hypotheses.evaluate(h.id,'supporting evidence',true);t('hypothesis updates',h.confidence>before);
 A.hypotheses.list=A.hypotheses.list.filter(x=>x.id!==h.id);A.hypotheses.sync();
 t('strategy select',!!A.meta.select());t('mood decay',!!A.mood.decay());
 t('recall no irrelevant',A.memory.recall('zzzqqq unrelated').length===0);
 const d1=A.mood.decay(),d2=A.mood.decay();t('mood decay stable',d1.valence===d2.valence&&d1.arousal===d2.arousal);
 const mm=await A.missions.create('selftest mission');for(let i=0;i<20;i++)await A.missions.update(mm.id,{progress:i});
 t('mission bounded',A.missions.list.filter(x=>x.id===mm.id).length===1&&A.memory.items.filter(x=>x.category==='mission').length===0);
 A.missions.list=A.missions.list.filter(x=>x.id!==mm.id);A.state.missions=A.missions.list;
 const fm=await A.memory.remember({content:'forget prefix target',consent:true});
 t('forget prefix',A.memory.forget(fm.id.slice(0,8)));
 let threw=false;try{A.mood.feel('x','nan',0);}catch(e){threw=true;}t('input validation',threw);
 t('redact email',!redact('mail a@b.com').includes('a@b.com'));
 return{passed:checks.filter(c=>c.pass).length,total:checks.length,checks};}
async function bootstrap(){const argv=process.argv.slice(2);
 if(argv.includes('--selftest'))setDataDir(fs.mkdtempSync(path.join(os.tmpdir(),'aria-selftest-'))); // isolated, never pollutes real data
 const aria=new ARIA();await aria.initialize();
 if(argv.includes('--selftest')){const r=await selftest(aria);console.log(JSON.stringify(r,null,2));
  process.exit(r.passed===r.total?0:1);}
 if(argv[0]==='--json'){const cmd=argv[1]||'status';let out;
  if(cmd==='status')out=aria.status();
  else if(cmd==='reflect')out=await aria.reflect();
  else if(cmd==='recall')out=aria.memory.recall(argv.slice(2).join(' ')).map(r=>({score:+r.score.toFixed(3),content:redact(r.memory.content)}));
  else if(cmd==='verify')out={journal:aria.journal.verify(),memory:aria.memory.verify()};
  else throw new Error('Unknown --json command: '+cmd);
  await aria.save();console.log(JSON.stringify(out));process.exit(0);}
 console.log('\nARIA — META-ALGORITHMIC GENESIS SYSTEM v'+CONFIG.version+'\n');
 const term=new CLI(aria);term.start();
 process.on('SIGINT',()=>aria.shutdown());process.on('SIGTERM',()=>aria.shutdown());}
if(require.main===module)bootstrap().catch(e=>{console.error('FATAL INITIALIZATION ERROR:',e);process.exit(1);});
module.exports={ARIA,Memory,Journal,Missions,Mood,MetaLearning,Hypotheses,Beliefs,Lab,redact,setDataDir,CONFIG,selftest};
