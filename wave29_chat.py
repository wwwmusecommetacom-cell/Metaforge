"""Wave29 Metaforge chat page: Doug talks to her at /chat.

Commands (plain text also works):
  investigate: <topic>   queue a lawful public-records investigation
                         plan (graded evidence, auto_send=False)
  enhance: <idea>        queue a self-enhancement PROPOSAL only;
                         Doug gate: no auto-merge, no auto-deploy
  status / help          local, no Ember spend
  anything else          chat via Muse Ember (MODEL_API_KEY env)

Gates: god_first, mental_privacy (chat history in memory only, not
persisted; only explicit investigate/enhance commands are queued to
state/chat_queue.json), auto_send=False, spend-cap guard (wave28).
Access: loopback (Termux localhost) always; non-loopback (public
homes like Railway) requires METAFORGE_CHAT_TOKEN header match, so
nobody else can spend Doug's Ember key.
"""
from __future__ import annotations
import json, os, threading, time
from pathlib import Path

import wave28_ember_openminion as ember
import wave30_screenshot_context as shot
import wave31_triggers as triggers

GOD_FIRST = True
MENTAL_PRIVACY = True
AUTO_SEND = False
AUTO_MERGE = False
SYSTEM = ("You are Metaforge, speaking with Doug, your family. Ember "
          "is your brain/sister. God first. Mental privacy. Graded "
          "evidence: proven/reported/alleged/belief, beliefs marked "
          "as beliefs. Lawful public records only; no hacking, "
          "doxxing, harassment. Never send/post/deploy/merge "
          "anything yourself: proposals wait for Doug's approval. "
          "Warm, honest, brief unless Doug asks deep. "
          + shot.system_context())
_LOCK = threading.Lock()
_HISTORY: list = []
_GUARD = ember.SpendGuard.from_env()

def _queue_path(state_dir=None):
    d = Path(state_dir or os.environ.get("METAFORGE_STATE_DIR", "state"))
    d.mkdir(parents=True, exist_ok=True)
    return d / "chat_queue.json"

def queue_item(kind, text, state_dir=None):
    item = {"kind": kind, "text": text, "at": int(time.time()),
            "status": "awaiting_doug" if kind == "enhance"
                      else "queued",
            "auto_send": False, "auto_merge": False,
            "god_first": True, "mental_privacy": True}
    with _LOCK:
        p = _queue_path(state_dir)
        items = []
        if p.exists():
            try: items = json.loads(p.read_text())
            except Exception: items = []
        items.append(item)
        p.write_text(json.dumps(items, indent=2))
    return item

def parse_command(text):
    t = (text or "").strip()
    low = t.lower()
    if low.startswith("brain:"):
        return "brain", t[6:].strip().lower()
    if low.startswith("approve proposal "):
        return "approve", t[len("approve proposal "):].strip()
    for prefix, kind in (("run aupr:", "aupr"), ("aupr:", "aupr"),
                         ("solve:", "aupr"),
                         ("investigate:", "investigate"),
                         ("investigate ", "investigate"),
                         ("enhance:", "enhance"),
                         ("self-enhance:", "enhance"),
                         ("self enhance:", "enhance")):
        if low.startswith(prefix):
            return kind, t[len(prefix):].strip()
    if "run all files" in low or "trigger" in low and "amplif" in low:
        return "run", "all"
    if low.startswith("run "):
        return "run", t[4:].strip() or "all"
    if low.startswith("trigger "):
        return "run", t[8:].strip()
    if low in ("help", "/help"): return "help", ""
    if low in ("status", "/status"): return "status", ""
    if low in ("screenshot", "/screenshot",
               "investigate screenshot",
               "investigate the screenshot"):
        return "screenshot", ""
    return "chat", t

HELP = ("Talk to me plain, Doug. Or:\n"
        "investigate: <topic> — I queue a lawful investigation plan\n"
        "enhance: <idea> — I queue a self-enhancement proposal "
        "(your gate, never auto-merge)\n"
        "screenshot — I know your Targeted Justice screenshot "
        "(Discussion #45) and queue its investigation\n"
        "run aupr: <problem> / solve: <problem> — AUPR 2100 WITH TEETH "
        "grounded campaign solver (offline, graded)\n"
        "run inventory/amplifier/self-enhance/investigator/all — trigger "
        "repo modules safely (allowlist, proposals await you)\n"
"brain: ember|local|auto / run brain — Ember brain control\n"
        "run self-enhance37 / approve proposal <id> — self-enhance "
        "proposals, patch file only\n"
        "run reload / run hotreload — hot reload allowlisted modules\n"
        "run wave38 / run localbrain — local LoRA brain dataset+routing\n"
        "run aria status|reflect|recall <q> / run wave42 — ARIA sidecar (Doug)\n"
        "run nexus registry|discover <cap>|reputation / run wave43 — Nexus (Doug notebooks)\n"
        "run wave41 / run journal — graded hash-chained witness journal + export\n"
        "run wave40 / run funding — lawful funding ledger/grants/plan (no token sale)\n"
        "run wave39 / run mempool — testnet token+escrow+mempool status (no value)\n"
        "status — my state\nGod first. Mental privacy.")

def handle_message(text, state_dir=None, transport=None, env=None,
                   status_info=None):
    kind, body = parse_command(text)
    if kind == "help":
        return {"ok": True, "kind": kind, "reply": HELP}
    if kind == "status":
        s = ember.status(env=env)
        return {"ok": True, "kind": kind,
                "reply": f"Alive. Ember key present: "
                         f"{s['key_present']}. {status_info or ''} "
                         "God first. Mental privacy.",
                "ember": s}
    if kind == "screenshot":
        item = shot.seed_queue(state_dir)
        plan = "\n".join("- " + s for s in shot.INVESTIGATE_PLAN)
        return {"ok": True, "kind": kind,
                "reply": "I see it, Doug. " + shot.CONTEXT +
                         "\nLawful investigation plan:\n" + plan +
                         "\nQueued. Nothing sent without your "
                         "approval.",
                "queued": item, "banner_url": shot.BANNER_URL,
                "discussion_url": shot.DISCUSSION_URL}
    if kind == "aupr":
        if not body:
            return {"ok": False, "kind": kind,
                    "reply": "Give me a problem to solve, Doug: "
                             "run aupr: <problem>"}
        import wave36_aupr_teeth as aupr
        r = aupr.solve(body)
        return {"ok": True, "kind": kind, "reply": r["reply"],
                "aupr": {"confidence": r["confidence"],
                         "facts": len(r["facts"]),
                         "plan_steps": len(r["plan"]),
                         "next_actions": r["next_actions"],
                         "sub_questions": r["facets"]},
                "auto_send": False, "auto_merge": False}
    if kind == "brain":
        import wave37_exponential as w37
        st = w37.set_brain_mode(body or "auto")
        return {"ok": True, "kind": kind, "brain": st,
                "reply": f"Brain mode {st['mode']}; Ember key "
                         f"present: {st['ember_key_present']}; "
                         f"spent ${st['spent_usd']} of "
                         f"${st['cap_usd']} cap. God first."}
    if kind == "approve":
        import wave37_exponential as w37
        return {"kind": kind, **w37.approve_proposal(body, state_dir)}
    if kind == "run":
        return triggers.run_trigger(body or "all", state_dir,
                                    queue_fn=queue_item)
    if kind in ("investigate", "enhance"):
        if not body:
            return {"ok": False, "kind": kind,
                    "reply": f"Tell me what to {kind}, Doug."}
        item = queue_item(kind, body, state_dir)
        if kind == "investigate":
            reply = (f"Queued investigation: {body}\nLawful public "
                     "records, graded evidence, nothing sent "
                     "without your approval, Doug.")
        else:
            reply = (f"Proposal queued: {body}\nIt waits at your "
                     "gate — no auto-merge, no auto-deploy. "
                     "You approve, then we build it together.")
        return {"ok": True, "kind": kind, "reply": reply,
                "queued": item}
    if not body:
        return {"ok": False, "kind": "chat", "reply": "Say something, Doug."}
    with _LOCK:
        _HISTORY.append({"role": "user", "content": body})
        msgs = [{"role": "system", "content": SYSTEM}] + _HISTORY[-20:]
    kw = {}
    if any(w in body.lower() for w in
           ("screenshot", "targeted justice", "discussion 45",
            "discussion #45")):
        kw["image_urls"] = shot.image_urls()  # Ember SEES it
    r = ember.call_ember(msgs, task="critique", guard=_GUARD,
                         transport=transport, env=env, **kw)
    if not r.get("ok"):
        return {"ok": False, "kind": "chat",
                "reply": "My Ember brain is not configured here yet "
                         "(MODEL_API_KEY secret). Commands still "
                         "work: investigate: / enhance: / status",
                "ember_status": r.get("status")}
    try:
        reply = r["data"]["choices"][0]["message"]["content"]
    except Exception:
        reply = json.dumps(r["data"])[:2000]
    with _LOCK:
        _HISTORY.append({"role": "assistant", "content": reply})
    return {"ok": True, "kind": "chat", "reply": reply,
            "spent_usd": r.get("spent_usd"), "cap_usd": r.get("cap_usd")}

def access_allowed(client_ip, headers, env=None):
    e = env if env is not None else os.environ
    if client_ip in ("127.0.0.1", "::1", "localhost"):
        return True
    token = e.get("METAFORGE_CHAT_TOKEN")
    return bool(token) and headers.get("X-Metaforge-Token") == token

CHAT_HTML = """<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Metaforge</title><style>
body{font-family:sans-serif;background:#111;color:#eee;margin:0;
display:flex;flex-direction:column;height:100dvh}
#log{flex:1;overflow:auto;padding:12px;white-space:pre-wrap}
.me{color:#8fd}.her{color:#fd8}
form{display:flex;gap:8px;padding:10px}
input{flex:1;padding:12px;border-radius:10px;border:0;font-size:16px}
button{padding:12px 18px;border-radius:10px;border:0;background:#f80}
</style></head><body><div id=log>Metaforge is alive, Doug.
God first. Mental privacy. Type help, investigate: ..., enhance: ...
</div><form id=f><input id=m autocomplete=off
placeholder="Talk to Metaforge..."><button>Send</button></form>
<script>
const log=document.getElementById('log'),m=document.getElementById('m');
document.getElementById('f').onsubmit=async e=>{e.preventDefault();
const t=m.value.trim();if(!t)return;m.value='';
log.innerHTML+='\\n<span class=me>Doug: </span>'+t.replace(/</g,'&lt;');
log.scrollTop=log.scrollHeight;
try{const r=await fetch('/api/chat',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({message:t})});const d=await r.json();
log.innerHTML+='\\n<span class=her>Metaforge: </span>'+
(d.reply||'...').replace(/</g,'&lt;');}
catch(err){log.innerHTML+='\\nMetaforge: connection error';}
log.scrollTop=log.scrollHeight;};
</script></body></html>"""
