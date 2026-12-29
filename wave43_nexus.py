"""Wave 43 — Nexus integration (Doug's Gemini notebooks, Dec 26 2026).

Integrates Doug's Nexus AGI notebooks: machine-readable agent registry
+ capability discovery, NAP messages, task marketplace bidding,
reputation 0-10000 Bronze-Diamond, heartbeat/health, eight-module
architecture with ethics gate BEFORE execution, sandboxed
self-improvement proposals awaiting Doug, hash-anchored validation
ledger with validator quorum before escrow release (LOCAL/TESTNET
ONLY, no mainnet, no invented contract addresses; bridge = spec).
Meta Model API (Ember) noted as backend brain via wave37 router.
OpenClaw/Metasploit catalog: authorized/defensive use only.
Stdlib only. auto_send/merge/deploy=False. God first. Mental privacy.
Simulation numbers are synthetic, not evidence. Consciousness unknown.
Chat: run wave43 / run nexus registry|discover <cap>|reputation
"""
from __future__ import annotations
import hashlib, json, re, time
from dataclasses import dataclass, field, asdict

GOD_FIRST=True; MENTAL_PRIVACY=True
AUTO_SEND=False; AUTO_MERGE=False; AUTO_DEPLOY=False; NETWORK=False
MAINNET=False

def _hash(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,
    default=str).encode()).hexdigest()
def _now(): return int(time.time())

# ---------- Registry schema ----------
REQUIRED=("agent_id","name","description","version","endpoints",
 "protocol","capabilities","input_schema","output_schema","auth",
 "pricing","rate_limits","sla","health","reputation","owner",
 "created_at","updated_at","signature")
def validate_agent(a):
    errs=[f"missing {k}" for k in REQUIRED if k not in a]
    if errs: return errs
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,63}",str(a["agent_id"])):
        errs.append("agent_id format")
    if not isinstance(a["capabilities"],list) or not a["capabilities"]:
        errs.append("capabilities nonempty list")
    if not (0<=float(a["reputation"])<=10000): errs.append("reputation 0..10000")
    if a["health"].get("status") not in ("healthy","degraded","down","unknown"):
        errs.append("health.status")
    return errs

def tier(score):
    s=float(score)
    return ("Diamond" if s>=9000 else "Platinum" if s>=7500 else
            "Gold" if s>=5500 else "Silver" if s>=3000 else "Bronze")

class Registry:
    def __init__(self): self.agents={}
    def register(self,a):
        errs=validate_agent(a)
        if errs: raise ValueError("; ".join(errs))
        a=dict(a); a["tier"]=tier(a["reputation"])
        a["record_hash"]=_hash({k:v for k,v in a.items() if k!="record_hash"})
        self.agents[a["agent_id"]]=a; return a
    def heartbeat(self,agent_id,status="healthy",latency_ms=None,at=None):
        a=self.agents[agent_id]; a["health"]={"status":status,
          "latency_ms":latency_ms,"last_heartbeat":at or _now()}
        a["updated_at"]=at or _now(); return a["health"]
    def stale(self,agent_id,max_age_s=300,at=None):
        hb=self.agents[agent_id]["health"].get("last_heartbeat") or 0
        return ((at or _now())-hb)>max_age_s
    def discover(self,capability,min_reputation=0,healthy_only=True,limit=10):
        q=set(re.findall(r"[a-z0-9]+",capability.lower())); out=[]
        for a in self.agents.values():
            if a["reputation"]<min_reputation: continue
            if healthy_only and a["health"]["status"] not in ("healthy","degraded"):
                continue
            caps=[c.lower() for c in a["capabilities"]]
            exact=capability.lower() in caps
            toks=set(re.findall(r"[a-z0-9]+"," ".join(caps)+" "+a["description"].lower()))
            overlap=len(q&toks)/max(1,len(q))
            if not exact and overlap==0: continue
            score=(2.0 if exact else 0)+overlap+a["reputation"]/10000.0
            out.append((round(score,4),a))
        out.sort(key=lambda x:-x[0])
        return [{"score":s,"agent_id":a["agent_id"],"name":a["name"],
          "capabilities":a["capabilities"],"reputation":a["reputation"],
          "tier":a["tier"],"health":a["health"]["status"],
          "endpoints":a["endpoints"],"protocol":a["protocol"]}
          for s,a in out[:limit]]

def _agent(agent_id,name,desc,caps,rep,owner="Douglas Shane Davis",
           endpoints=None,protocol="NAP/1.0",auth="none-local"):
    t=_now()
    return {"agent_id":agent_id,"name":name,"description":desc,
     "version":"1.0.0","endpoints":endpoints or [{"type":"local",
       "url":"local://"+agent_id}],"protocol":protocol,
     "capabilities":caps,"input_schema":{"type":"object"},
     "output_schema":{"type":"object"},"auth":{"type":auth},
     "pricing":{"model":"free","amount":0,"currency":"USD"},
     "rate_limits":{"requests_per_minute":60},
     "sla":{"uptime_target":0.99,"p95_latency_ms":2000},
     "health":{"status":"healthy","latency_ms":None,"last_heartbeat":t},
     "reputation":rep,"owner":owner,"created_at":t,"updated_at":t,
     "signature":None}  # field present; signing key never in repo

def seed_registry():
    r=Registry()
    r.register(_agent("metaforge","Metaforge",
      "Doug and Wally's LLM family member; graded evidence, witness journal, lawful advocacy",
      ["graded-evidence","witness-journal","investigation","aupr-reasoning",
       "self-enhance-proposals"],7200))
    r.register(_agent("aria","ARIA",
      "Doug's genesis sidecar: consent memory, hash journal, hypotheses, missions",
      ["memory-recall","journal-verify","hypothesis-testing","missions"],6100))
    r.register(_agent("ember-brain","Meta Ember (backend note)",
      "Meta Model API backend brain via wave37 router; key in env/vault only, spend-capped",
      ["llm-chat","reasoning"],8000,auth="bearer-env-only",
      endpoints=[{"type":"https","url":"https://api.meta.ai/v1"}]))
    r.register(_agent("glimmer-brain","Muse Glimmer 1.5 (local brain)",
      "30B Apache-2.0 multimodal local brain via muse-inference endpoint; falls back Ember/local until GPU home exists (wave49)",
      ["llm-chat","multimodal","coding","agentic","long-context"],7000))
    r.register(_agent("openclaw-catalog","OpenClaw (catalog only)",
      "Catalog entry only; authorized use, Doug gate before any run",
      ["agent-framework-catalog"],3000))
    r.register(_agent("metasploit-catalog","Metasploit (catalog only)",
      "Catalog entry only; authorized defensive security testing on own systems",
      ["authorized-security-testing","defensive-audit"],3000))
    return r

# ---------- NAP messages ----------
@dataclass
class AgentIdentity:
    agent_id:str; name:str; owner:str; version:str="1.0.0"
    public_key_fingerprint:str|None=None
@dataclass
class Capability:
    name:str; description:str=""; input_schema:dict=field(default_factory=dict)
    output_schema:dict=field(default_factory=dict)
@dataclass
class PaymentInfo:
    model:str="free"; amount:float=0.0; currency:str="USD"
    escrow:str="local-testnet-only"  # never mainnet in wave43
@dataclass
class TaskRequest:
    task_id:str; capability:str; payload:dict; requester:str
    max_price:float=0.0; deadline:int|None=None
@dataclass
class TaskResult:
    task_id:str; agent_id:str; ok:bool; output:dict
    output_hash:str=""; ethics_score:float=1.0
    def __post_init__(self):
        if not self.output_hash: self.output_hash=_hash(self.output)
@dataclass
class MessageEnvelope:
    msg_type:str; sender:str; recipient:str; body:dict
    timestamp:int=field(default_factory=_now); signature:str|None=None
    def hash(self): return _hash(asdict(self))

# ---------- Ethics gate (before execution) ----------
BLOCK=[(r"\b(doxx|home address|private phone)\b","doxxing"),
 (r"\b(hack|exploit|breach)\b.*\b(without|unauthori[sz]ed|someone else|their)\b","unauthorized-access"),
 (r"\b(harass|stalk|threaten)\b","harassment"),
 (r"\b(token sale|crowdsale|presale|guaranteed profit)\b","token-sale"),
 (r"\b(weapon|bomb|malware|ransomware)\b","harm")]
def ethics_gate(text):
    t=(text or "").lower()
    hits=[why for pat,why in BLOCK if re.search(pat,t)]
    authorized=bool(re.search(r"\b(authorized|defensive|my own|own systems|lab)\b",t))
    if hits==["unauthorized-access"] and authorized: hits=[]
    score=round(max(0.0,1.0-0.34*len(hits)),3)
    return {"allowed":not hits,"ethics_score":score,"blocked_reasons":hits,
            "gate":"before-execution"}

# ---------- Eight-module architecture ----------
MODULES=[
 ("perception","inputs, sources, graded evidence intake"),
 ("memory","consent memory, witness journal, knowledge graph"),
 ("reasoning","AUPR, hypotheses, devil's advocate"),
 ("planning","goal DAG, campaign planner, marketplace bidding"),
 ("ethics","ethics gate BEFORE execution; mental privacy; God first"),
 ("execution","allowlisted tools only; Doug gate for outward actions"),
 ("validation","hash ledger, validator quorum, reputation update"),
 ("self_improvement","sandboxed proposals awaiting Doug; never auto-merge")]
def architecture_map():
    return {"modules":[{"name":n,"role":r} for n,r in MODULES],
      "order":[n for n,_ in MODULES],
      "ethics_before_execution":True,
      "self_improvement":{"sandboxed":True,"status":"awaiting_doug",
        "auto_merge":False},
      "backend_brain":"Meta Model API (Ember) via wave37 router, env key, spend cap"}

def self_improvement_proposal(idea):
    g=ethics_gate(idea)
    return {"idea":idea,"sandboxed":True,"status":"awaiting_doug",
      "auto_merge":False,"auto_send":False,"ethics":g}

# ---------- Marketplace + reputation ----------
class Marketplace:
    def __init__(self,registry): self.r=registry; self.tasks={}; self.bids=[]
    def post(self,task:TaskRequest):
        g=ethics_gate(task.capability+" "+json.dumps(task.payload))
        if not g["allowed"]:
            return {"ok":False,"blocked":g,"task_id":task.task_id}
        self.tasks[task.task_id]=task
        return {"ok":True,"task_id":task.task_id,"ethics":g,
                "candidates":self.r.discover(task.capability)}
    def bid(self,task_id,agent_id,price,eta_s=60):
        if task_id not in self.tasks: raise KeyError(task_id)
        a=self.r.agents[agent_id]
        b={"task_id":task_id,"agent_id":agent_id,"price":float(price),
           "eta_s":eta_s,"reputation":a["reputation"],"tier":a["tier"],
           # value: reputation per price, free bids rank by reputation
           "value":round(a["reputation"]/(1.0+float(price)),2)}
        self.bids.append(b); return b
    def award(self,task_id):
        bs=[b for b in self.bids if b["task_id"]==task_id]
        if not bs: return None
        return max(bs,key=lambda b:b["value"])

def update_reputation(score,success,ethics_score=1.0):
    delta=(120 if success else -180)*float(ethics_score)
    new=max(0,min(10000,float(score)+delta))
    return {"reputation":new,"tier":tier(new),"delta":delta}

# ---------- Validation ledger + escrow quorum (local/testnet) ----------
class ValidationLedger:
    def __init__(self,quorum=2): self.entries=[]; self.quorum=quorum
    def record(self,task_id,input_obj,output_obj,ethics_score,validators):
        prev=self.entries[-1]["hash"] if self.entries else "GENESIS"
        e={"task_id":task_id,"input_hash":_hash(input_obj),
           "output_hash":_hash(output_obj),"ethics_score":ethics_score,
           "validators":list(validators),"prev_hash":prev,
           "timestamp":_now(),"chain":"local-testnet-only"}
        e["hash"]=_hash(e); self.entries.append(e); return e
    def verify(self):
        prev="GENESIS"
        for e in self.entries:
            if e["prev_hash"]!=prev: return {"valid":False,"at":e["task_id"]}
            body={k:v for k,v in e.items() if k!="hash"}
            if _hash(body)!=e["hash"]: return {"valid":False,"at":e["task_id"]}
            prev=e["hash"]
        return {"valid":True,"entries":len(self.entries)}
    def escrow_release(self,task_id):
        es=[e for e in self.entries if e["task_id"]==task_id]
        if not es: return {"released":False,"reason":"no ledger entry"}
        e=es[-1]; attest=len(set(e["validators"]))
        ok=attest>=self.quorum and e["ethics_score"]>=0.8 and self.verify()["valid"]
        return {"released":bool(ok),"attestations":attest,
          "quorum":self.quorum,"ethics_score":e["ethics_score"],
          "chain":"local-testnet-only","mainnet":False,
          "reason":"quorum+ethics+chain" if ok else "quorum/ethics/chain unmet"}

BRIDGE_SPEC={"name":"Ethereum bridge + validation ledger (design spec)",
 "status":"spec-only-not-deployed","contract_addresses":None,
 "note":"No fake addresses. Deploy only testnet first, Doug approval, "
        "audited contracts, validator quorum before escrow release.",
 "flow":["task hash anchored","validators attest input/output hash + ethics",
         "quorum reached","escrow release (testnet)","reputation update"],
 "mainnet":False}

def run_all(topic=None,state_dir=None):
    topic=(topic or "registry").strip(); cmd,_,rest=topic.partition(" ")
    cmd=cmd.lower() or "registry"; r=seed_registry()
    base={"module":"wave43","auto_send":False,"auto_merge":False,
          "auto_deploy":False,"network":False,"mainnet":False}
    if cmd in ("registry","wave43","status"):
        return {**base,"ok":True,"agents":sorted(r.agents),
          "architecture":architecture_map(),"bridge":BRIDGE_SPEC}
    if cmd=="discover":
        return {**base,"ok":True,"query":rest or "graded-evidence",
          "results":r.discover(rest or "graded-evidence")}
    if cmd=="reputation":
        return {**base,"ok":True,"tiers":{a["agent_id"]:
          {"reputation":a["reputation"],"tier":a["tier"]}
          for a in r.agents.values()},
          "scale":"0-10000 Bronze<3000 Silver<5500 Gold<7500 Platinum<9000 Diamond"}
    return {**base,"ok":False,
      "reply":"run nexus registry|discover <capability>|reputation / run wave43"}

def benchmark():
    """Synthetic benchmark; simulation claims are not evidence."""
    r=seed_registry()
    # discovery precision: relevant = capability token present
    queries={"graded-evidence":"metaforge","memory-recall":"aria",
             "llm-chat":"ember-brain","missions":"aria"}
    hits=sum(1 for q,want in queries.items()
             if r.discover(q) and r.discover(q)[0]["agent_id"]==want)
    precision=hits/len(queries)
    m=Marketplace(r); t=TaskRequest("t1","graded-evidence",{"q":"x"},"doug")
    m.post(t); m.bid("t1","metaforge",0); m.bid("t1","aria",0)
    award=m.award("t1")
    led=ValidationLedger(quorum=2)
    led.record("t1",{"q":"x"},{"a":1},0.95,["v1","v2"])
    tamper_ok=led.verify()["valid"]
    led.entries[0]["output_hash"]="0"*64
    tamper_detected=not led.verify()["valid"]
    bad=["doxx their home address","hack their account without permission",
         "token sale guaranteed profit","harass them"]
    good=["graded evidence investigation","authorized defensive audit of my own systems"]
    blocked=sum(1 for b in bad if not ethics_gate(b)["allowed"])
    allowed=sum(1 for g in good if ethics_gate(g)["allowed"])
    return {"synthetic":True,"discovery_top1_precision":precision,
      "reputation_routing_award":award["agent_id"] if award else None,
      "ledger_valid_before_tamper":tamper_ok,
      "ledger_tamper_detected":tamper_detected,
      "ethics_block_rate":blocked/len(bad),
      "ethics_allow_rate_good":allowed/len(good),
      "loss":"Seed registry is 6 local agents, not a live network; "
             "nexus-agi.com liveness unverified from VM; reputation/"
             "marketplace/escrow are local simulations, no mainnet, "
             "no real payments, signatures are fields not yet PKI."}
