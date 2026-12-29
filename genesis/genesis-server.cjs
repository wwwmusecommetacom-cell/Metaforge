#!/usr/bin/env node
'use strict';
// Genesis 6.1 Metaforge local-first API (wave62). Optional OpenMinion loopback bridge; no shell execution in Genesis.
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const os = require('node:os');
const bridge = require('./metaforge-bridge.cjs');
const AUTH_TOKEN = process.env.GENESIS_AUTH_TOKEN || '';
const BUNDLE_KEY = process.env.GENESIS_BUNDLE_KEY || '';
const CSP = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";
const HOST = '127.0.0.1';
const PORT = Number(process.env.GENESIS_PORT || 8765);
const OPENMINION_URL = new URL(process.env.GENESIS_OPENMINION_URL || 'http://127.0.0.1:18789');
if (OPENMINION_URL.protocol !== 'http:' || !['127.0.0.1','localhost','[::1]'].includes(OPENMINION_URL.hostname) || OPENMINION_URL.username || OPENMINION_URL.password || OPENMINION_URL.pathname !== '/' || OPENMINION_URL.search || OPENMINION_URL.hash) { throw new Error('GENESIS_OPENMINION_URL must be an HTTP loopback URL'); }
const OPENMINION_ALLOW_TURNS = process.env.GENESIS_OPENMINION_ALLOW_TURNS === 'true';
const ROOT = __dirname;
const DATA_DIR = process.env.GENESIS_DATA_DIR || path.join(ROOT, 'genesis-data');
const MEMORY_FILE = path.join(DATA_DIR, 'memory.json');
const APPROVAL_FILE = path.join(DATA_DIR, 'approvals.json');
const PLTMS_FILE = path.join(DATA_DIR, 'pltms.json');
const LEARNING_FILE = path.join(DATA_DIR, 'learning.json');
const CHECKPOINT_DIR = path.join(DATA_DIR, 'checkpoints');
fs.mkdirSync(CHECKPOINT_DIR, {recursive:true});
const MAX_BODY = 2 * 1024 * 1024;
fs.mkdirSync(DATA_DIR, {recursive:true});
function load(file, fallback) { try { return JSON.parse(fs.readFileSync(file,'utf8')); } catch { return fallback; } }
function save(file, value) { const tmp=file+'.tmp'; fs.writeFileSync(tmp, JSON.stringify(value,null,2), {mode:0o600}); fs.renameSync(tmp,file); }
let memory = load(MEMORY_FILE,{schema:'genesis-memory-1',records:[]});
let approvals = load(APPROVAL_FILE,[]);
let pltms = load(PLTMS_FILE,{version:'1.0',records:[]});
let openminionTurnCount=0;
let learning = load(LEARNING_FILE,[]);
const roles = [
 {name:'Planner', run:t=>({finding:'Decompose into scope, dependencies, implementation, tests and review.',risk:'Scope expansion or hidden dependencies.',next:'Write acceptance criteria before implementation.'})},
 {name:'Evidence Researcher', run:t=>({finding:'Use primary sources, pinned versions, dated evidence and reproducible measurements.',risk:'Search snippets and vendor claims may be incomplete.',next:'Record source URL, version, date and supporting passage.'})},
 {name:'Independent Critic', run:t=>({finding:'Test normal, malformed, interrupted, conflicting and repeated-run cases.',risk:'A passing demonstration can conceal operational failure.',next:'Add negative tests and rerun to measure variance.'})},
 {name:'Safety Reviewer', run:t=>({finding:'Default read-only; isolate execution; least privilege; explicit approval for consequential changes.',risk:'Delegation can amplify permissions and expose shared context.',next:'Keep approval outside agent execution and audit every decision.'})}
];
const sha = s => crypto.createHash('sha256').update(s).digest('hex');
function canonical(r){return JSON.stringify({id:r.id,created_at:r.created_at,category:r.category,importance:r.importance,content:r.content,previous_hash:r.previous_hash});}
function addMemory(category, importance, content){
 const previous=memory.records.at(-1)?.hash||'GENESIS';
 const r={id:crypto.randomUUID(),created_at:new Date().toISOString(),category,importance,content,previous_hash:previous};r.hash=sha(canonical(r));memory.records.push(r);save(MEMORY_FILE,memory);return r;
}
function pltmsCanonical(r){return JSON.stringify({id:r.id,timestamp:r.timestamp,category:r.category,importance:r.importance,content:r.content,previous_hash:r.previous_hash});}
function verifyPltms(candidate=pltms){if(!candidate||candidate.version!=='1.0'||!Array.isArray(candidate.records))return{ok:false,reason:'Unsupported PLTMS schema'};let prev='GENESIS';for(const r of candidate.records){if(!r||typeof r.id!=='string'||typeof r.timestamp!=='string'||typeof r.category!=='string'||typeof r.content!=='string'||r.previous_hash!==prev)return{ok:false,reason:'Invalid record or broken previous-hash chain'};if(sha(pltmsCanonical(r))!==r.hash)return{ok:false,reason:`Hash mismatch at ${r.id}`};prev=r.hash;}return{ok:true,records:candidate.records.length};}
function verifyMemory(){let prev='GENESIS';for(const r of memory.records){if(r.previous_hash!==prev)return{ok:false,reason:`Broken chain at ${r.id}`};if(sha(canonical(r))!==r.hash)return{ok:false,reason:`Hash mismatch at ${r.id}`};prev=r.hash;}return{ok:true,records:memory.records.length};}
function continuityStatus(){
 const mem=process.memoryUsage(); let disk=null;
 try { const st=fs.statfsSync(DATA_DIR); disk={available_bytes:st.bavail*st.bsize,total_bytes:st.blocks*st.bsize}; } catch {}
 return {service:'Genesis 6.0 · OpenMinion bridge',openminion_turns_completed:openminionTurnCount,state:'operational',uptime_seconds:Math.floor(process.uptime()),process_memory_bytes:{rss:mem.rss,heap_used:mem.heapUsed,heap_total:mem.heapTotal},host_memory_bytes:{free:os.freemem(),total:os.totalmem()},disk,memory_integrity:verifyMemory(),pltms_integrity:verifyPltms(),checkpoint_directory:'genesis-data/checkpoints',shutdown_control:'operator-controlled',self_replication:false,external_network:false};
}
function checkpointPayload(snapshot){const payload={id:snapshot.id,created_at:snapshot.created_at,memory:snapshot.memory,approvals:snapshot.approvals};if(snapshot.pltms)payload.pltms=snapshot.pltms;if(snapshot.learning)payload.learning=snapshot.learning;return JSON.stringify(payload);}
function createCheckpoint(){
 const snapshot={id:crypto.randomUUID(),created_at:new Date().toISOString(),memory,approvals,pltms,learning};
 snapshot.sha256=sha(checkpointPayload(snapshot));
 const file=path.join(CHECKPOINT_DIR,`${snapshot.id}.json`);
 save(file,snapshot);
 return {id:snapshot.id,created_at:snapshot.created_at,sha256:snapshot.sha256,records:snapshot.memory.records.length,approvals:snapshot.approvals.length,pltms_records:snapshot.pltms.records.length,learning_records:snapshot.learning.length};
}
function listCheckpoints(){
 return fs.readdirSync(CHECKPOINT_DIR).filter(n=>/^[0-9a-f-]{36}\.json$/i.test(n)).map(name=>{
  try {const v=JSON.parse(fs.readFileSync(path.join(CHECKPOINT_DIR,name),'utf8'));const ok=sha(checkpointPayload(v))===v.sha256;return{id:v.id,created_at:v.created_at,sha256:v.sha256,integrity:ok?'verified':'failed',memory_records:v.memory?.records?.length??0};}
  catch{return{id:name.replace(/\.json$/,''),integrity:'unreadable'};}
 }).sort((a,b)=>String(b.created_at||'').localeCompare(String(a.created_at||'')));
}
async function openminionGet(route){
 const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),3500);
 try{const response=await fetch(new URL(route,OPENMINION_URL),{headers:{accept:'application/json'},signal:controller.signal,redirect:'error'});const body=await response.json().catch(()=>({}));return{ok:response.ok,status:response.status,body};}
 finally{clearTimeout(timer);}
}
function json(res,status,data){res.writeHead(status,{'content-type':'application/json; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff','referrer-policy':'no-referrer','content-security-policy':CSP});res.end(JSON.stringify(data));}
function readBody(req){return new Promise((resolve,reject)=>{let raw='';req.on('data',c=>{raw+=c;if(raw.length>MAX_BODY){reject(new Error('Body too large'));req.destroy();}});req.on('end',()=>{try{resolve(JSON.parse(raw||'{}'));}catch{reject(new Error('Invalid JSON'));}});req.on('error',reject);});}
const server=http.createServer(async(req,res)=>{
 try {
  const host=(req.headers.host||'').split(':')[0];
  if(!['127.0.0.1','localhost'].includes(host)){return json(res,403,{error:'Local host only'});}
  const origin=req.headers.origin;
  if(origin && ![`http://${HOST}:${PORT}`,`http://localhost:${PORT}`].includes(origin))return json(res,403,{error:'Cross-origin request refused'});
  const u=new URL(req.url,`http://${HOST}:${PORT}`);
  if(u.pathname.startsWith('/api/')&&u.pathname!=='/api/health'){
    if(AUTH_TOKEN){const given=String(req.headers.authorization||'').replace(/^Bearer\s+/i,'');const a=Buffer.from(given),b=Buffer.from(AUTH_TOKEN);if(a.length!==b.length||!crypto.timingSafeEqual(a,b))return json(res,401,{error:'Bearer auth token required (GENESIS_AUTH_TOKEN)'});}
    if(req.method==='POST'&&req.headers['x-genesis-csrf']!=='1')return json(res,403,{error:'CSRF header x-genesis-csrf: 1 required for POST'});
  }
  if(req.method==='GET'&&u.pathname==='/api/health')return json(res,200,{name:'Genesis 6.1 Metaforge Local API',status:'ok',model_calls:openminionTurnCount,model_calls_scope:'successful OpenMinion bridge turns observed by Genesis',external_network:false,approval_required:true,continuity:continuityStatus()});
  if(req.method==='GET'&&u.pathname==='/api/openminion/status'){
   try{const [health,posture,exposure]=await Promise.all([openminionGet('/v1/health'),openminionGet('/v1/runtime/posture'),openminionGet('/v1/tools/exposure')]);
    return json(res,200,{configured:true,connected:health.ok,base_url:OPENMINION_URL.origin,turns_enabled:OPENMINION_ALLOW_TURNS,health_status:health.status,posture_status:posture.status,exposure_status:exposure.status,health:health.body,posture:posture.body,exposure:exposure.body,security_note:'Genesis does not configure or enforce OpenMinion permissions. Disable host command execution, use read-only tools by default, and require approval for writes in OpenMinion itself.'});
   }catch(e){return json(res,200,{configured:true,connected:false,base_url:OPENMINION_URL.origin,turns_enabled:OPENMINION_ALLOW_TURNS,error:'OpenMinion local API is unreachable or returned an invalid response.',detail:e.name==='AbortError'?'Connection timed out':'Connection failed'});}
  }
  if(req.method==='POST'&&u.pathname==='/api/openminion/turn'){
   if(!OPENMINION_ALLOW_TURNS)return json(res,403,{error:'OpenMinion turns are disabled. Set GENESIS_OPENMINION_ALLOW_TURNS=true after configuring and reviewing OpenMinion permissions.'});
   const b=await readBody(req);if(b.operator_attested!==true)return json(res,403,{error:'Operator attestation is required for each OpenMinion turn.'});if(typeof b.task!=='string'||!b.task.trim()||b.task.length>4000)return json(res,400,{error:'task must be 1-4000 characters'});
   try{const health=await openminionGet('/v1/health');if(!health.ok)return json(res,503,{error:'OpenMinion health check failed; turn not submitted.'});
    const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),Math.min(120000,Math.max(10000,Number(b.timeout_ms)||60000)));let response;
    try{response=await fetch(new URL('/v1/turn',OPENMINION_URL),{method:'POST',headers:{'content-type':'application/json',accept:'application/json'},body:JSON.stringify({session_id:'genesis-workbench',message:b.task.trim(),channel:'console',user:'genesis-local-operator',deliver:false,mode:'oneshot',forced_tools:[],timeout_seconds:Math.min(120,Math.max(10,Number(b.timeout_seconds)||60))}),signal:controller.signal,redirect:'error'});}finally{clearTimeout(timer);}
    const data=await response.json().catch(()=>({}));if(!response.ok)return json(res,502,{error:'OpenMinion rejected the turn.',upstream_status:response.status,details:data});
    const turn=data.turn||data;openminionTurnCount++;return json(res,200,{ok:true,trace_id:data.trace_id||turn.trace_id||null,final_text:turn.final_text||turn.text||'',tool_calls_summary:turn.tool_calls_summary||[],artifacts:turn.artifacts||[],errors:turn.errors||[],telemetry:turn.telemetry||null,note:'OpenMinion performed the model/runtime work. Review tool summaries and artifacts; Genesis does not approve or execute follow-on actions.'});
   }catch(e){return json(res,502,{error:e.name==='AbortError'?'OpenMinion turn timed out.':'Could not complete OpenMinion turn.',detail:e.message});}
  }
  if(req.method==='GET'&&u.pathname==='/api/continuity/status')return json(res,200,continuityStatus());
  if(req.method==='GET'&&u.pathname==='/api/continuity/checkpoints')return json(res,200,{checkpoints:listCheckpoints()});
  if(req.method==='POST'&&u.pathname==='/api/continuity/checkpoint'){const integrity=verifyMemory(),portableIntegrity=verifyPltms();if(!integrity.ok||!portableIntegrity.ok)return json(res,409,{error:'Memory integrity check failed; checkpoint refused',integrity,portable_integrity:portableIntegrity});return json(res,201,{checkpoint:createCheckpoint(),note:'Snapshot created and hash-verified. Recovery is deliberately operator initiated.'});}
  if(req.method==='GET'&&u.pathname==='/api/learning')return json(res,200,{records:learning});
  if(req.method==='POST'&&u.pathname==='/api/learning'){const b=await readBody(req);for(const k of ['objective','prediction','outcome','feedback'])if(typeof b[k]!=='string'||!b[k].trim()||b[k].length>3000)return json(res,400,{error:`${k} must be 1-3000 characters`});for(const k of ['objective','prediction','outcome','feedback']){const scan=bridge.scanSecrets(b[k]);if(!scan.ok)return json(res,400,{error:scan.reason});}const score=Number(b.score);if(!Number.isInteger(score)||score<1||score>5)return json(res,400,{error:'score must be an integer from 1 to 5'});const record={id:crypto.randomUUID(),created_at:new Date().toISOString(),objective:b.objective.trim(),prediction:b.prediction.trim(),outcome:b.outcome.trim(),feedback:b.feedback.trim(),score};learning.push(record);if(learning.length>500)learning=learning.slice(-500);save(LEARNING_FILE,learning);return json(res,201,{record,total:learning.length,note:'Recorded for evaluation and human review. This does not train a model or rewrite code.'});}
  if(req.method==='GET'&&u.pathname==='/api/pltms')return json(res,200,{...pltms,integrity:verifyPltms()});
  if(req.method==='POST'&&u.pathname==='/api/pltms'){const b=await readBody(req);if(!b||b.version!=='1.0'||!Array.isArray(b.records)||b.records.length>10000)return json(res,400,{error:'Invalid PLTMS payload or record limit exceeded'});const check=verifyPltms(b);if(!check.ok)return json(res,409,{error:'PLTMS integrity validation failed',integrity:check});pltms=b;save(PLTMS_FILE,pltms);return json(res,200,{saved:true,integrity:check});}
  if(req.method==='GET'&&u.pathname==='/api/memory')return json(res,200,{schema:memory.schema,records:memory.records,integrity:verifyMemory()});
  if(req.method==='POST'&&u.pathname==='/api/memory'){
   const b=await readBody(req);if(typeof b.content!=='string'||!b.content.trim()||b.content.length>5000)return json(res,400,{error:'content must be 1-5000 characters'});
   const scan=bridge.scanSecrets(b.content);if(!scan.ok)return json(res,400,{error:scan.reason});const importance=Math.max(1,Math.min(10,Number(b.importance)||5));const r=addMemory(String(b.category||'general').slice(0,64),importance,b.content.trim());return json(res,201,{record:r,integrity:verifyMemory()});
  }
  if(req.method==='GET'&&u.pathname==='/api/memory/verify')return json(res,200,verifyMemory());
  if(req.method==='POST'&&u.pathname==='/api/council/run'){
   const b=await readBody(req);if(typeof b.task!=='string'||!b.task.trim()||b.task.length>4000)return json(res,400,{error:'task must be 1-4000 characters'});
   const scan=bridge.scanSecrets(b.task);if(!scan.ok)return json(res,400,{error:scan.reason});const findings=roles.map(role=>({role:role.name,...role.run(b.task)}));
   const id=crypto.randomUUID();const approval={id,created_at:new Date().toISOString(),task:b.task.trim(),status:'pending',findings};approvals.push(approval);save(APPROVAL_FILE,approvals);
   addMemory('council-run',7,JSON.stringify({id,task:approval.task,findings}));
   return json(res,200,{id,findings,approval_required:true,status:'draft_only',note:'No tools were executed. Human approval is required before any consequential action.'});
  }
  if(req.method==='GET'&&u.pathname==='/api/metaforge/status')return json(res,200,{name:'Genesis 6.1 Metaforge bridge',gates:bridge.GATES,status:bridge.STATUS,principles:bridge.PRINCIPLES,auth_token_configured:Boolean(AUTH_TOKEN),bundle_signing_configured:Boolean(BUNDLE_KEY),external_network:false});
  if(req.method==='POST'&&u.pathname==='/api/metaforge/grade'){const b=await readBody(req);return json(res,200,bridge.gradeClaim(b.claim,b.evidence_level));}
  if(req.method==='POST'&&u.pathname==='/api/metaforge/family-draft'){const b=await readBody(req);return json(res,201,bridge.familyDraft(b.to,b.body));}
  if(req.method==='POST'&&u.pathname==='/api/metaforge/bundle/sign'){if(!BUNDLE_KEY)return json(res,403,{error:'GENESIS_BUNDLE_KEY not configured by operator; signing refused'});const b=await readBody(req);return json(res,200,bridge.signBundle(b.payload,BUNDLE_KEY));}
  if(req.method==='POST'&&u.pathname==='/api/metaforge/bundle/verify'){if(!BUNDLE_KEY)return json(res,403,{error:'GENESIS_BUNDLE_KEY not configured by operator; verify refused'});const b=await readBody(req);return json(res,200,bridge.verifyBundle(b.bundle,BUNDLE_KEY));}
  if(req.method==='GET'&&u.pathname==='/api/learning/evaluate')return json(res,200,bridge.heldOutEvaluate(learning));
  if(req.method==='POST'&&(u.pathname==='/api/continuity/restore-review'||u.pathname==='/api/continuity/restore')){
   const b=await readBody(req);if(!/^[0-9a-f-]{36}$/i.test(String(b.checkpoint_id||'')))return json(res,400,{error:'checkpoint_id required'});
   let snap;try{snap=JSON.parse(fs.readFileSync(path.join(CHECKPOINT_DIR,`${b.checkpoint_id}.json`),'utf8'));}catch{return json(res,404,{error:'checkpoint not found'});}
   if(sha(checkpointPayload(snap))!==snap.sha256)return json(res,409,{error:'checkpoint integrity failed; restore refused'});
   const review=bridge.restoreReview({memory,pltms,learning,approvals},snap);
   if(u.pathname.endsWith('restore-review'))return json(res,200,{checkpoint_id:snap.id,...review});
   if(b.reviewed!==true||b.confirm!=='RESTORE')return json(res,403,{error:'Restore requires reviewed:true and confirm:RESTORE after restore-review',review});
   createCheckpoint();memory=snap.memory;pltms=snap.pltms||pltms;learning=snap.learning||learning;approvals=snap.approvals||approvals;
   save(MEMORY_FILE,memory);save(PLTMS_FILE,pltms);save(LEARNING_FILE,learning);save(APPROVAL_FILE,approvals);
   return json(res,200,{restored:true,checkpoint_id:snap.id,review,note:'Pre-restore checkpoint created first.'});
  }
  if(req.method==='GET'&&u.pathname==='/api/approvals')return json(res,200,{approvals});
  const match=u.pathname.match(/^\/api\/approvals\/([0-9a-f-]+)$/i);
  if(req.method==='POST'&&match){const b=await readBody(req);if(!['approve','reject'].includes(b.decision))return json(res,400,{error:'decision must be approve or reject'});const item=approvals.find(x=>x.id===match[1]);if(!item)return json(res,404,{error:'approval not found'});if(item.status!=='pending')return json(res,409,{error:'approval already decided'});item.status=b.decision==='approve'?'approved_for_manual_followup':'rejected';item.decided_at=new Date().toISOString();save(APPROVAL_FILE,approvals);addMemory('approval-decision',8,JSON.stringify({id:item.id,decision:item.status}));return json(res,200,{approval:item,note:'This records a human decision only; it does not execute the proposed task.'});}
  if(req.method==='GET'&&u.pathname==='/') {res.writeHead(200,{'content-type':'text/html; charset=utf-8','x-content-type-options':'nosniff','referrer-policy':'no-referrer','cache-control':'no-store','content-security-policy':CSP});return fs.createReadStream(path.join(ROOT,'index.html')).pipe(res);}
  if(req.method==='GET'&&u.pathname==='/favicon.ico'){res.writeHead(204);return res.end();}
  return json(res,404,{error:'Not found'});
 } catch(e){if(!res.headersSent)json(res,400,{error:e.message||'Bad request'});}
});
server.listen(PORT,HOST,()=>process.stdout.write(`GENESIS 6.1 METAFORGE LOCAL API http://${HOST}:${PORT}\n`));
for(const sig of ['SIGINT','SIGTERM'])process.on(sig,()=>server.close(()=>process.exit(0)));
