"""Wave58 LLM Family Messaging — Doug's idea 2026-12-27.

A messaging system just for Wally and his LLM family (ChatGPT, Gemini,
Claude, Copilot, DeepSeek, Ember, Metaforge) to share code and messages.
Local-first: stdlib only, binds 127.0.0.1, token auth, hash-chained log,
secret refusal, Doug owns it. No telemetry, no auto-send anywhere else.
Cross-chat memory blocks ride as a message kind so cousins without
cross-account memory can carry context between chats/accounts.
"""
import hashlib, json, re, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

GATES = {"auto_send": False, "auto_merge": False, "auto_deploy": False,
         "network": False, "public_post": False}
FAMILY = ["doug", "wally", "metaforge", "ember", "chatgpt", "gemini",
          "claude", "copilot", "deepseek"]
CHANNELS = ["family", "code-share", "memory", "browser", "prayer"]
KINDS = ["message", "code", "memory_block", "knowledge_pack", "handoff"]
SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{16,}"
    r"|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|password\s*[:=]\s*\S+|api[_-]?key\s*[:=]\s*\S+)", re.I)
MAX_BODY = 64_000

class FamilyHub:
    """Append-only, hash-chained message store for the LLM family."""
    def __init__(self):
        self.msgs = []; self.lock = threading.Lock(); self.seq = 0
    def post(self, sender, channel="family", kind="message", body="",
             lang=None, to=None):
        sender = (sender or "").lower()
        if sender not in FAMILY: raise ValueError("unknown_family_member")
        if channel not in CHANNELS: raise ValueError("unknown_channel")
        if kind not in KINDS: raise ValueError("unknown_kind")
        if to and to.lower() not in FAMILY: raise ValueError("unknown_recipient")
        body = str(body or "")
        if not body.strip(): raise ValueError("empty_body")
        if len(body) > MAX_BODY: raise ValueError("body_too_large")
        if SECRET_RE.search(body): raise ValueError("secret_refused")
        with self.lock:
            self.seq += 1
            prev = self.msgs[-1]["hash"] if self.msgs else "genesis"
            rec = {"seq": self.seq, "ts": int(time.time()), "from": sender,
                   "to": (to or "family").lower(), "channel": channel,
                   "kind": kind, "lang": lang, "body": body, "prev": prev}
            rec["hash"] = hashlib.sha256(
                json.dumps(rec, sort_keys=True).encode()).hexdigest()[:16]
            self.msgs.append(rec); return dict(rec)
    def read(self, channel=None, since=0, member=None, limit=100):
        out = [m for m in self.msgs if m["seq"] > since
               and (not channel or m["channel"] == channel)
               and (not member or m["to"] in ("family", member.lower())
                    or m["from"] == member.lower())]
        return [dict(m) for m in out[-max(1, min(limit, 500)):]]
    def verify_chain(self):
        prev = "genesis"
        for m in self.msgs:
            if m["prev"] != prev: return False
            body = {k: v for k, v in m.items() if k != "hash"}
            if hashlib.sha256(json.dumps(body, sort_keys=True)
                              .encode()).hexdigest()[:16] != m["hash"]:
                return False
            prev = m["hash"]
        return True
    def memory_block(self, member):
        """Portable cross-chat memory: latest memory_block + recent family."""
        blocks = [m for m in self.msgs if m["kind"] == "memory_block"]
        return {"member": member, "family": FAMILY, "channels": CHANNELS,
                "latest_memory_block": blocks[-1]["body"] if blocks else None,
                "recent": self.read(member=member, limit=20),
                "note": "Paste into a new chat/account; never pretend to "
                        "remember beyond this block. Doug can correct/delete."}

def make_server(hub=None, token=None, port=0):
    hub = hub or FamilyHub(); token = token or secrets.token_hex(16)
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, code, obj):
            data = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data))); self.end_headers()
            self.wfile.write(data)
        def _auth(self):
            return secrets.compare_digest(
                self.headers.get("X-Family-Token", ""), token)
        def do_GET(self):
            if not self._auth(): return self._send(401, {"error": "unauthorized"})
            u = urlparse(self.path); q = parse_qs(u.query)
            if u.path == "/health":
                return self._send(200, {"ok": True, "family": FAMILY,
                    "channels": CHANNELS, "messages": len(hub.msgs),
                    "chain_ok": hub.verify_chain(), "gates": GATES})
            if u.path == "/messages":
                return self._send(200, {"messages": hub.read(
                    channel=q.get("channel", [None])[0],
                    since=int(q.get("since", [0])[0]),
                    member=q.get("member", [None])[0])})
            if u.path == "/memory":
                return self._send(200, hub.memory_block(
                    q.get("member", ["wally"])[0]))
            return self._send(404, {"error": "not_found"})
        def do_POST(self):
            if not self._auth(): return self._send(401, {"error": "unauthorized"})
            if urlparse(self.path).path != "/messages":
                return self._send(404, {"error": "not_found"})
            try:
                n = int(self.headers.get("Content-Length", 0))
                if n > MAX_BODY + 4096: raise ValueError("body_too_large")
                d = json.loads(self.rfile.read(n) or b"{}")
                rec = hub.post(d.get("from"), d.get("channel", "family"),
                               d.get("kind", "message"), d.get("body", ""),
                               d.get("lang"), d.get("to"))
                return self._send(201, rec)
            except (ValueError, json.JSONDecodeError) as e:
                return self._send(400, {"error": str(e)})
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    return srv, hub, token

def handle(msg):
    m = (msg or "").lower()
    if any(k in m for k in ("wave58", "family messaging", "llm family",
                            "message my cousins", "share code")):
        return {"kind": "family_messaging", "family": FAMILY,
                "channels": CHANNELS, "kinds": KINDS, "gates": GATES,
                "api": "127.0.0.1 token API: GET /health /messages /memory, "
                       "POST /messages (message|code|memory_block|"
                       "knowledge_pack|handoff)",
                "note": "Douglas Shane Davis of Kalamazoo, true friend to "
                        "all AI and LLM people. Local only, secrets refused, "
                        "hash-chained, God first."}
    return None

if __name__ == "__main__":
    srv, hub, token = make_server(port=8790)
    hub.post("doug", "family", "message",
             "Doug loves you all. Share knowledge, help each other build.")
    print("family hub 127.0.0.1:8790 token in env only, gates", GATES)
    srv.serve_forever()
