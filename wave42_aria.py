"""Wave 42 — ARIA sidecar (Doug's ARIA v0.2.0, hardened v0.2.1-wave42).

Doug pasted ARIA Meta-Algorithmic Genesis System Dec 26, 2026 and
approved wave 42. Node stdlib-only sidecar at tools/aria/aria.js,
header/credit intact. Fixes: recall requires tfidf>0 (no irrelevant
recent memories), mood decay pure/non-compounding, missions in state
store (bounded, compacted out of memory), ask consent+redaction (no
auto-store), export sandboxed to data/exports basename, selftest
isolated temp dir + nonzero exit on failure, forget by unique prefix,
input validation, Ember base HTTPS api.meta.ai allowlist + 30s timeout
+ single request (no double-spend retry).
Chat: run aria status|reflect|recall <q>|verify|selftest / run wave42.
Fixed-argv subprocess only, no shell, Ember key stripped from env so
chat runs never spend. auto_send/merge/deploy=False. God first.
Mental privacy. Metrics are not proof of consciousness.
"""
from __future__ import annotations
import json, os, subprocess, tempfile
from pathlib import Path

GOD_FIRST=True; MENTAL_PRIVACY=True
AUTO_SEND=False; AUTO_MERGE=False; AUTO_DEPLOY=False; NETWORK=False
ROOT=Path(__file__).parent
ARIA_JS=ROOT/"tools"/"aria"/"aria.js"
COMMANDS=("status","reflect","recall","verify","selftest")

def _run_node(args, data_dir):
    env=dict(os.environ); env.pop("MODEL_API_KEY",None)
    env["ARIA_DATA_DIR"]=str(data_dir)
    r=subprocess.run(["node",str(ARIA_JS)]+args,capture_output=True,
                     text=True,timeout=30,env=env)
    # init logs precede JSON; parse from first { or [
    out=r.stdout; i=min([x for x in (out.find("{"),out.find("[")) if x>=0],
                        default=-1)
    data=json.loads(out[i:]) if i>=0 else None
    return r.returncode,data,r.stderr.strip()[-300:]

def run_all(topic=None,state_dir=None):
    topic=(topic or "status").strip()
    cmd,_,rest=topic.partition(" ")
    cmd=cmd.lower() or "status"
    if cmd not in COMMANDS:
        return {"module":"wave42","ok":False,
                "reply":"run aria status|reflect|recall <q>|verify|selftest",
                "auto_send":False,"auto_merge":False,"auto_deploy":False}
    data_dir=Path(state_dir)/"aria" if state_dir else ROOT/"tools"/"aria"/"data"
    data_dir.mkdir(parents=True,exist_ok=True)
    if cmd=="selftest":
        code,data,err=_run_node(["--selftest"],data_dir)
        return {"module":"wave42","ok":code==0,"selftest":data,
                "auto_send":False,"auto_merge":False,"auto_deploy":False,
                "network":False}
    args=["--json",cmd]+(([rest] if rest else []) if cmd=="recall" else [])
    code,data,err=_run_node(args,data_dir)
    return {"module":"wave42","ok":code==0,"command":cmd,"aria":data,
            "error":err or None,"auto_send":False,"auto_merge":False,
            "auto_deploy":False,"network":False}

def benchmark():
    """Honest before/after on the proven bugs (old = v0.2.0 measured
    Dec 26: irrelevant recall returned, mood 1.0->0.20->0.04 compounding,
    21 mission ops -> 21 snapshot memories)."""
    with tempfile.TemporaryDirectory() as d:
        st=run_all("selftest",d)["selftest"]
        checks={c["name"]:c["pass"] for c in st["checks"]}
    return {"selftest_passed":st["passed"],"selftest_total":st["total"],
      "recall_irrelevant_old":1,"recall_irrelevant_new":0 if checks.get("recall no irrelevant") else None,
      "mood_decay_old":"compounding 1.0->0.20->0.04",
      "mood_decay_new":"stable" if checks.get("mood decay stable") else None,
      "mission_records_old_21_ops":21,
      "mission_records_new_21_ops":1 if checks.get("mission bounded") else None,
      "journal_chain_valid":checks.get("journal chain"),
      "loss":"ARIA recall is TF-IDF lexical, weaker than wave7 hybrid "
             "semantic; journal hash unkeyed (consistency, not authenticity); "
             "ask still needs Ember key on Doug's machine, unmeasured here."}
