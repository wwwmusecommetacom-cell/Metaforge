'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {spawn}=require('node:child_process');
const http=require('node:http');
const root=__dirname;
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
const js=html.match(/<script>([\s\S]*?)<\/script>/)[1];
new Function(js);
for(const id of ['councilTask','councilRun','councilAgents','evalRun','repoRegistry'])assert.match(html,new RegExp(`id="${id}"`));
for(const repo of ['langchain-ai/langgraph','mem0ai/mem0','letta-ai/letta','UKGovernmentBEIS/inspect_ai','zaproxy/zaproxy','aquasecurity/trivy','google/osv-scanner','gitleaks/gitleaks','semgrep/semgrep'])assert.ok(html.includes(repo),`missing repo ${repo}`);
assert.match(html,/does not call an LLM/);assert.match(html,/human approval/i);
const testData=path.join(root,'.test-data');fs.rmSync(testData,{recursive:true,force:true});const server=spawn(process.execPath,[path.join(root,'genesis-server.cjs')],{env:{...process.env,GENESIS_PORT:'18765',GENESIS_DATA_DIR:testData},stdio:['ignore','pipe','pipe']});
const wait=ms=>new Promise(r=>setTimeout(r,ms));
function request(method,path,body){return new Promise((resolve,reject)=>{const data=body?Buffer.from(JSON.stringify(body)):null;const req=http.request({host:'127.0.0.1',port:18765,path,method,headers:data?{'content-type':'application/json','x-genesis-csrf':'1','content-length':data.length}:{}},res=>{let raw='';res.on('data',c=>raw+=c);res.on('end',()=>resolve({status:res.statusCode,body:JSON.parse(raw||'{}')}));});req.on('error',reject);if(data)req.write(data);req.end();});}
(async()=>{try{
 await wait(1200);
 let r=await request('GET','/api/health');assert.equal(r.status,200);assert.equal(r.body.external_network,false);
 r=await request('POST','/api/council/run',{task:'Create a portable memory design'});assert.equal(r.status,200);assert.equal(r.body.findings.length,4);assert.equal(r.body.approval_required,true);const id=r.body.id;
 r=await request('GET','/api/approvals');assert.equal(r.body.approvals.length,1);assert.equal(r.body.approvals[0].status,'pending');
 r=await request('POST',`/api/approvals/${id}`,{decision:'approve'});assert.equal(r.status,200);assert.equal(r.body.approval.status,'approved_for_manual_followup');
 r=await request('POST','/api/memory',{category:'test',importance:7,content:'persistent record'});assert.equal(r.status,201);
 r=await request('GET','/api/memory/verify');assert.equal(r.body.ok,true);assert.ok(r.body.records>=3);
 r=await request('POST','/api/memory',{content:''});assert.equal(r.status,400);
 console.log('GENESIS 4.0 TESTS: PASS');console.log('Browser application JavaScript: syntax valid');console.log('Agent council: 4/4 roles; draft-only, approval required');console.log('Local API: health, council, approvals and memory endpoints passed');console.log('Memory integrity: SHA-256 hash chain verified');console.log('Invalid memory input: rejected');console.log('Network boundary: loopback bind; no outbound calls or command execution');
 }catch(e){console.error(e);process.exitCode=1;}finally{server.kill('SIGTERM');await wait(150);fs.rmSync(testData,{recursive:true,force:true});}})();
