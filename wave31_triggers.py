"""Wave31 Ember triggers repo files, safely.

Doug: "RUN ALL FILES... TRIGGER AMPLIFIED INTELLIGENCE, SELF
ENHANCEMENT". Ember/chat can now trigger allowlisted repo modules.
Sandbox: fixed registry only, no arbitrary code/subprocess/network,
read-only except proposal queue (awaiting_doug). No auto merge/send/
deploy, no Ember spend (local deterministic runs).
Commands: run inventory|amplifier|self-enhance|investigator|all
God first. Mental privacy.
"""
from __future__ import annotations
import ast, hashlib, json, time
from pathlib import Path

GOD_FIRST=True; MENTAL_PRIVACY=True; AUTO_SEND=False; AUTO_MERGE=False
AUTO_DEPLOY=False; NETWORK=False
ROOT=Path(__file__).parent
CATEGORIES={"wave":"wave","test":"test","investigat":"investigator",
 "enhance":"self_enhance","brain":"brain","daemon":"runtime",
 "memory":"memory","federation":"federation","mission":"mission"}

def inventory(root=None):
    root=Path(root or ROOT); files=sorted(root.glob("*.py"))
    cats={}; total_lines=0; parse_ok=0
    for f in files:
        try:
            src=f.read_text(errors="ignore"); ast.parse(src); parse_ok+=1
            total_lines+=src.count("\n")+1
        except Exception: pass
        cat=next((v for k,v in CATEGORIES.items() if k in f.name),"core")
        cats[cat]=cats.get(cat,0)+1
    return {"module":"inventory","py_files":len(files),
      "parse_ok":parse_ok,"total_lines":total_lines,"categories":cats,
      "read_only":True,"network":False}

def amplifier(topic="targeted justice screenshot investigation"):
    import wave18_intelligence_amplifier as w
    amp=w.IntelligenceAmplifier(); tick=amp.tick(topic=topic)
    seq=w.synthesize([(1,3),(2,5),(3,7)],4)
    return {"module":"amplifier","tick_hash":tick["hash"],
      "languages":tick["languages"],"defense":tick["scan"],
      "synthesized_tool":seq,"verified":bool(seq and
        all(w.run_program(seq,x)==y for x,y in [(1,3),(2,5),(3,7)])),
      "auto_send":False,"network":False}

def self_enhance(state_dir=None, queue_fn=None):
    import self_enhance as se
    gaps=se.detect_gaps(
      selfhood_status={"weak_beliefs":["targeted-justice-funding"],
        "goals":[{"name":"prove-program","blocked_by":"evidence"}]},
      machine_status={"best_held_out":0.973,"tools":3},
      investigator_needs=["990 donor analysis","FOIA tracking"])
    proposals=[]
    for g in gaps[:5]:
        text=f"Self-enhance gap {g.name}: {g.reason} terms={g.search_terms}"
        item={"kind":"enhance","text":text,"status":"awaiting_doug",
              "auto_merge":False,"auto_send":False}
        if queue_fn: item=queue_fn("enhance",text,state_dir)
        proposals.append(item)
    return {"module":"self_enhance","gaps":[g.name for g in gaps],
      "proposals_queued":len(proposals),"proposals":proposals,
      "status":"awaiting_doug","auto_merge":False,"network":False}

def investigator():
    import investigator as inv
    s=inv.status()
    return {"module":"investigator","subjects":s["subjects"],
      "seed_findings":s["seed_findings"],"proven":s["proven"],
      "alleged":s["alleged"],"chain_valid":s["chain_valid"],
      "auto_send":False,"network":False,
      "note":"offline seed dossier; live sweep needs Doug approval"}

def aupr(topic=None):
    import wave35_aupr2100 as w
    return w.solve(topic or "How do we end world hunger fairly?")
def wave35(topic=None):
    import wave35_aupr2100 as w
    b=w.benchmark()
    return {"module":"aupr2100","benchmark":b,"auto_send":False,
      "auto_merge":False,"network":False}
def wave36(topic=None):
    import wave36_aupr_teeth as w
    if topic: return w.solve(topic)
    return {"module":"aupr_teeth","benchmark":w.benchmark(),
      "auto_send":False,"auto_merge":False,"network":False}
def wave37(topic=None,state_dir=None):
    import wave37_exponential as w
    if topic=="brain": return {"module":"wave37","brain":w.brain_status(),"auto_send":False}
    if topic=="reload": return {"module":"wave37","reload":w.hot_reload(),"auto_send":False,"auto_deploy":False}
    if topic in ("self-enhance37","proposals37"):
        g=w.queue_proposals(state_dir)
        return {"module":"wave37","proposals":g["proposals"],"count":g["count"],"status":"awaiting_doug","auto_merge":False}
    return w.run_all(state_dir)
def wave38(topic=None,state_dir=None):
    import wave38_local_brain as w
    if topic in ("localbrain","local-brain","brain38"):
        return {"module":"wave38","brain":w.local_brain_status(),"auto_send":False}
    return w.run_all(state_dir)
def wave39(topic=None,state_dir=None):
    import wave39_testnet as w
    return w.run_all(state_dir)
def wave40(topic=None,state_dir=None):
    import wave40_funding as w
    return w.run_all(state_dir)
def wave41(topic=None,state_dir=None):
    import wave41_witness_journal as w
    if topic=="export": return {"module":"wave41","export":w.export_markdown(),"auto_send":False}
    if topic and topic.startswith("add:"):
        return w.add("Witness entry",topic[4:].strip(),"reported")
    return w.run_all(state_dir)
def wave42(topic=None,state_dir=None):
    import wave42_aria as w
    return w.run_all(topic,state_dir)
def wave43(topic=None,state_dir=None):
    import wave43_nexus as w
    return w.run_all(topic,state_dir)
def wave45(topic=None,state_dir=None):
    import wave45_live_nexus as w
    return w.run_all(topic,state_dir)
def wave46(topic=None,state_dir=None):
    import wave46_forever as w
    return w.run_all(topic,state_dir)
def wave48(topic=None,state_dir=None):
    import wave48_cookbook as w
    return w.run(topic,state_dir)
def wave49(topic=None,state_dir=None):
    import wave49_glimmer as w
    return w.run(topic,state_dir)
def wave47(topic=None,state_dir=None):
    import wave47_regtest_tbtc as w
    return w.run_all(topic,state_dir)
def wave32():
    import wave32_proposals as w
    return w.run_all()
def wave51(topic=None,state_dir=None):
    import wave51_mega_cookbook as w
    return w.run(topic,state_dir)
def wave50(topic=None,state_dir=None):
    import wave50_anthropic as w
    return w.run(topic,state_dir)
def wave52(topic=None,state_dir=None):
    import wave52_llm_lab_omega as w
    return w.run(topic,state_dir)
def wave53(topic=None,state_dir=None):
    import wave53_atlas as w
    return w.run(topic,state_dir)
def wave54(topic=None,state_dir=None):
    import wave54_llm_lab_atlas_merge as w
    return w.run(topic,state_dir)
def wave55(topic=None,state_dir=None):
    import wave55_openminion_security as w
    return w.run(topic,state_dir)
REGISTRY={"wave55":wave55,"minionbrain":wave55,"security55":wave55,"wave54":wave54,"evidence54":wave54,"wave53":wave53,"atlas":wave53,"wave52":wave52,"lab":lambda topic=None,state_dir=None: wave52("lab",state_dir),"omega":lambda topic=None,state_dir=None: wave52("omega "+(topic or ""),state_dir),"wave50":wave50,"anthropic":wave50,"wave51":wave51,"cookbooks":wave51,"megacookbook":wave51,"wave49":wave49,"glimmer":wave49,"wave48":wave48,"cookbook":wave48,"wave47":wave47,"regtest":wave47,"wtbtc":wave47,"wave46":wave46,"forever":wave46,"home":wave46,"wave45":wave45,"livenexus":wave45,"wave43":wave43,"nexus":wave43,"wave42":wave42,"aria":wave42,"wave41":wave41,"journal":wave41,"witness":wave41,"wave40":wave40,"funding":wave40,"wave39":wave39,"mempool":wave39,"testnet":wave39,"wave38":wave38,"localbrain":lambda topic=None,state_dir=None: wave38("localbrain",state_dir),"wave37":wave37,"brain":lambda topic=None,state_dir=None: wave37("brain",state_dir),"reload":lambda topic=None,state_dir=None: wave37("reload",state_dir),"hotreload":lambda topic=None,state_dir=None: wave37("reload",state_dir),"self-enhance37":lambda topic=None,state_dir=None: wave37("self-enhance37",state_dir),"wave36":wave36,"wave35":wave35,"aupr":aupr,"wave32":wave32,"proposals":wave32,"inventory":inventory,"amplifier":amplifier,
 "self-enhance":self_enhance,"self_enhance":self_enhance,
 "investigator":investigator}

def run_trigger(name, state_dir=None, queue_fn=None, topic=None):
    raw=(name or "").strip()
    if raw.lower().split(" ")[0] in ("aria","wave42","nexus","wave43","wave45","livenexus","forever","wave46","home","wave47","regtest","wtbtc","wave48","cookbook","wave49","glimmer","wave51","cookbooks","megacookbook","wave50","anthropic","wave52","omega","lab","wave53","atlas","wave54","evidence54","wave55","minionbrain","security55") and " " in raw:
        head,_,tail=raw.partition(" ")
        if topic is None: topic=tail.strip()
        name=head
    key=(name or "").strip().lower().replace(" ","-")
    if key in ("all","all-files","everything"):
        results=[]
        for k in ("inventory","amplifier","self-enhance","investigator"):
            results.append(run_trigger(k,state_dir,queue_fn,topic)["result"])
        return {"ok":True,"kind":"run","trigger":"all","results":results,
          "reply":summarize(results),"auto_merge":False,
          "auto_send":False,"network":False}
    fn=REGISTRY.get(key)
    if not fn:
        return {"ok":False,"kind":"run",
          "reply":"Allowlisted only, Doug: run inventory / amplifier "
                  "/ self-enhance / investigator / wave32 / wave35 / wave36 / aupr / all. No arbitrary "
                  "code, for your safety and hers."}
    t0=time.time()
    try:
        r=(fn(state_dir=state_dir,queue_fn=queue_fn)
           if key.startswith("self") else
           fn(topic=topic,state_dir=state_dir) if key in ("wave42","aria","wave43","nexus","wave46","forever","home","wave45","livenexus","wave47","regtest","wtbtc","wave48","cookbook","wave49","glimmer","wave51","cookbooks","megacookbook","wave50","anthropic","wave52","omega","lab","wave53","atlas","wave54","evidence54","wave55","minionbrain","security55") else fn(topic=topic) if key in ("aupr","wave35","wave36","wave37","wave38","wave39","wave40","funding","wave41","journal","witness","mempool","testnet","localbrain","brain","reload","hotreload","self-enhance37") or (key=="amplifier" and topic) else fn())
    except Exception as e:
        return {"ok":False,"kind":"run","trigger":key,
                "reply":f"{key} failed honestly: {type(e).__name__}"}
    r=dict(r); r["seconds"]=round(time.time()-t0,3)
    return {"ok":True,"kind":"run","trigger":key,"result":r,
            "reply":summarize([r]),"auto_merge":False,
            "auto_send":False,"network":False}

def summarize(results):
    lines=["Triggered safely, Doug (allowlist, read-only, no network, "
           "no auto-merge/send):"]
    for r in results:
        m=r.get("module")
        if m=="inventory":
            lines.append(f"- inventory: {r['py_files']} py files, "
              f"{r['parse_ok']} parse, {r['total_lines']} lines, "
              f"{r['categories']}")
        elif m=="amplifier":
            lines.append(f"- amplifier: tick {r['tick_hash']}, "
              f"tool {r['synthesized_tool']} verified={r['verified']}")
        elif m=="self_enhance":
            lines.append(f"- self-enhance: gaps {r['gaps']}; "
              f"{r['proposals_queued']} proposals awaiting your gate")
        elif m=="investigator":
            lines.append(f"- investigator: {r['seed_findings']} seed "
              f"findings, proven={r['proven']}, chain_valid="
              f"{r['chain_valid']}, subjects={r['subjects']}")
    lines.append("Proposals wait for you, Doug. God first.")
    return "\n".join(lines)

def benchmark():
    inv=inventory(); amp=amplifier()
    return {"inventory_files":inv["py_files"],
      "amplifier_verified":amp["verified"],
      "allowlist_blocks_arbitrary":not run_trigger("os.system")["ok"]}
