"""Wave 45 — Live Nexus network (Doug: "MAKE IT A LIVE NETWORK").

Turns wave43's local registry into a live HTTP service on Metaforge's
daemon: public registry/discovery/health/well-known, register +
heartbeat, reputation, task submit/status with execution Doug-gated
(never auto-executed). Persistence: atomic JSON in state dir.
Security: secrets rejected recursively, body size + rate limits,
optional API key env for POSTs, CORS read-only (GET only).
Single Railway node — not decentralized yet; signatures are fields,
PKI signing is next. No mainnet, no spending, no spam.
God first. Mental privacy. auto_send/merge/deploy=False.
Chat: run wave45
"""
from __future__ import annotations
import hashlib, hmac, json, os, re, threading, time, uuid
from pathlib import Path
import wave43_nexus as w43

VERSION = "wave45-live-nexus-1"
AUTO_SEND = AUTO_MERGE = AUTO_DEPLOY = False
MAINNET = False
MAX_BODY = 16384
SECRET_KEYS = {"api_key", "apikey", "api-key", "password", "passwd",
    "secret", "private_key", "privatekey", "seed_phrase", "mnemonic",
    "authorization", "bearer", "access_token", "refresh_token",
    "client_secret", "session_cookie"}
SECRET_VALUE = re.compile(
    r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{16,}|github_pat_\S+|"
    r"AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"xox[bap]-[A-Za-z0-9-]{10,})")

def _now(): return int(time.time())

def find_secret(obj, path=""):
    """Return path of first secret-looking key/value, else None."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in SECRET_KEYS:
                return f"{path}.{k}" if path else str(k)
            hit = find_secret(v, f"{path}.{k}" if path else str(k))
            if hit: return hit
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hit = find_secret(v, f"{path}[{i}]")
            if hit: return hit
    elif isinstance(obj, str) and SECRET_VALUE.search(obj):
        return path or "value"
    return None

class RateLimiter:
    def __init__(self, limit=60, window_s=60):
        self.limit, self.window, self.hits = limit, window_s, {}
        self._lock = threading.Lock()
    def allow(self, key, at=None):
        at = at or time.time()
        with self._lock:
            xs = [t for t in self.hits.get(key, [])
                  if at - t < self.window]
            if len(xs) >= self.limit:
                self.hits[key] = xs; return False
            xs.append(at); self.hits[key] = xs; return True

class LiveNexus:
    def __init__(self, state_path=None, api_key=None, rate_limit=60):
        self.path = Path(state_path) if state_path else None
        self.api_key = (api_key if api_key is not None
                        else os.environ.get("METAFORGE_NEXUS_API_KEY"))
        self.limiter = RateLimiter(rate_limit)
        self._lock = threading.Lock()
        self.registry = w43.seed_registry()
        self.tasks = {}
        self.started_at = _now()
        self._load()

    # ---------- persistence (atomic) ----------
    def _load(self):
        if not self.path or not self.path.exists(): return
        try:
            data = json.loads(self.path.read_text())
        except Exception:
            return  # corrupt state: keep seeds, never crash daemon
        for a in data.get("agents", []):
            if not w43.validate_agent(a):
                a["tier"] = w43.tier(a["reputation"])
                self.registry.agents[a["agent_id"]] = a
        self.tasks = {t["task_id"]: t for t in data.get("tasks", [])
                      if isinstance(t, dict) and "task_id" in t}
    def _save(self):
        if not self.path: return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"agents": list(self.registry.agents.values()),
                   "tasks": list(self.tasks.values())}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2))
        os.replace(tmp, self.path)  # atomic on POSIX

    # ---------- helpers ----------
    def _public(self, a):
        return {k: a.get(k) for k in (
            "agent_id", "name", "description", "version", "endpoints",
            "protocol", "capabilities", "auth", "pricing",
            "rate_limits", "sla", "health", "reputation", "tier",
            "owner", "created_at", "updated_at", "record_hash")}
    def _auth_ok(self, headers):
        if not self.api_key: return True
        given = (headers or {}).get("x-api-key", "")
        return hmac.compare_digest(str(given), str(self.api_key))

    def well_known(self, base=""):
        return {"name": "Metaforge Nexus", "version": VERSION,
          "protocol": "NAP/1.0", "owner": "Douglas Shane Davis",
          "description": "Live agent registry/discovery. God first. "
                         "Mental privacy. Graded evidence.",
          "endpoints": {
            "registry": f"{base}/api/nexus/registry",
            "discover": f"{base}/api/nexus/discover?capability=",
            "health": f"{base}/api/nexus/health",
            "register": f"{base}/api/nexus/agents/register",
            "heartbeat": f"{base}/api/nexus/agents/heartbeat",
            "reputation": f"{base}/api/nexus/reputation/{{agent_id}}",
            "task_submit": f"{base}/api/nexus/tasks/submit",
            "task_status": f"{base}/api/nexus/tasks/{{task_id}}"},
          "agents": len(self.registry.agents),
          "mainnet": False, "auto_execute": False,
          "note": "Single node; PKI signatures next."}

    # ---------- routing (pure, testable) ----------
    def handle(self, method, path, query=None, body=None,
               headers=None, client_ip="local", base=""):
        query = query or {}; headers = {str(k).lower(): v
                                         for k, v in (headers or {}).items()}
        if not self.limiter.allow(f"{client_ip}:{method}"):
            return 429, {"ok": False, "error": "rate limited"}
        if method == "GET":
            return self._get(path, query, base)
        if method == "POST":
            if not self._auth_ok(headers):
                return 401, {"ok": False, "error": "API key required"}
            if body is None: body = {}
            if not isinstance(body, dict):
                return 400, {"ok": False, "error": "JSON object required"}
            hit = find_secret(body)
            if hit:
                return 400, {"ok": False,
                             "error": f"secret rejected at {hit}; "
                                      "never send keys to the registry"}
            return self._post(path, body)
        return 405, {"ok": False, "error": "method not allowed"}

    def _get(self, path, query, base):
        r = self.registry
        if path == "/.well-known/nexus-agi.json":
            return 200, {"ok": True, **self.well_known(base)}
        if path == "/api/nexus/health":
            healthy = sum(1 for a in r.agents.values()
                          if a["health"]["status"] == "healthy")
            return 200, {"ok": True, "status": "ok", "version": VERSION,
              "agents": len(r.agents), "healthy": healthy,
              "tasks": len(self.tasks),
              "uptime_seconds": _now() - self.started_at,
              "mainnet": False, "auto_execute": False}
        if path == "/api/nexus/registry":
            return 200, {"ok": True, "version": VERSION,
              "count": len(r.agents),
              "agents": [self._public(a) for a in
                         sorted(r.agents.values(),
                                key=lambda x: -x["reputation"])]}
        if path == "/api/nexus/discover":
            cap = str(query.get("capability", [""])[0]
                      if isinstance(query.get("capability"), list)
                      else query.get("capability", ""))[:120]
            if not cap:
                return 400, {"ok": False,
                             "error": "capability query required"}
            try: min_rep = float(query.get("min_reputation", [0])[0]
                if isinstance(query.get("min_reputation"), list)
                else query.get("min_reputation", 0))
            except Exception: min_rep = 0
            return 200, {"ok": True, "query": cap,
                         "results": r.discover(cap, min_rep)}
        m = re.fullmatch(r"/api/nexus/reputation/([a-z0-9_-]+)", path)
        if m:
            a = r.agents.get(m.group(1))
            if not a: return 404, {"ok": False, "error": "unknown agent"}
            return 200, {"ok": True, "agent_id": a["agent_id"],
              "reputation": a["reputation"], "tier": a["tier"],
              "scale": "0-10000 Bronze<3000 Silver<5500 Gold<7500 "
                       "Platinum<9000 Diamond"}
        m = re.fullmatch(r"/api/nexus/tasks/([A-Za-z0-9_-]+)", path)
        if m:
            t = self.tasks.get(m.group(1))
            if not t: return 404, {"ok": False, "error": "unknown task"}
            return 200, {"ok": True, "task": t}
        return 404, {"ok": False, "error": "not found"}

    def _post(self, path, body):
        with self._lock:
            if path == "/api/nexus/agents/register":
                return self._register(body)
            if path == "/api/nexus/agents/heartbeat":
                aid = str(body.get("agent_id", ""))
                if aid not in self.registry.agents:
                    return 404, {"ok": False, "error": "unknown agent"}
                status = str(body.get("status", "healthy"))
                if status not in ("healthy", "degraded", "down"):
                    return 400, {"ok": False, "error": "bad status"}
                health = self.registry.heartbeat(
                    aid, status, body.get("latency_ms"))
                self._save()
                return 200, {"ok": True, "agent_id": aid,
                             "health": health}
            if path == "/api/nexus/tasks/submit":
                return self._submit(body)
            return 404, {"ok": False, "error": "not found"}

    def _register(self, body):
        aid = str(body.get("agent_id", ""))[:64]
        name = str(body.get("name", ""))[:120]
        caps = body.get("capabilities")
        if not aid or not name or not isinstance(caps, list) or not caps:
            return 400, {"ok": False, "error":
                "agent_id, name, capabilities[] required"}
        caps = [str(c)[:80] for c in caps[:32]]
        is_new = aid not in self.registry.agents
        # New agents cannot self-inflate reputation; seeds keep theirs.
        rep = body.get("reputation", 1000)
        try: rep = float(rep)
        except Exception: rep = 1000
        if is_new: rep = max(0, min(rep, 3000))
        a = w43._agent(aid, name,
            str(body.get("description", ""))[:1000], caps, rep,
            owner=str(body.get("owner", "unknown"))[:120],
            endpoints=body.get("endpoints") if isinstance(
                body.get("endpoints"), list) else None,
            protocol=str(body.get("protocol", "NAP/1.0"))[:40])
        if isinstance(body.get("version"), str):
            a["version"] = body["version"][:40]
        if isinstance(body.get("signature"), str):
            a["signature"] = body["signature"][:512]
        try:
            saved = self.registry.register(a)
        except ValueError as e:
            return 400, {"ok": False, "error": str(e)}
        self._save()
        return (201 if is_new else 200), {"ok": True,
            "agent": self._public(saved)}

    def _submit(self, body):
        cap = str(body.get("capability", ""))[:120]
        payload = body.get("payload", {})
        if not cap or not isinstance(payload, dict):
            return 400, {"ok": False, "error":
                "capability + payload{} required"}
        gate = w43.ethics_gate(cap + " " + json.dumps(payload)[:4000])
        task = {"task_id": uuid.uuid4().hex[:16], "capability": cap,
          "payload": payload,
          "requester": str(body.get("requester", "anonymous"))[:120],
          "status": "awaiting_doug" if gate["allowed"] else "blocked",
          "ethics": gate, "auto_execute": False,
          "candidates": self.registry.discover(cap)
                        if gate["allowed"] else [],
          "created_at": _now(),
          "note": "Execution is Doug-gated; nothing auto-runs."}
        self.tasks[task["task_id"]] = task
        self._save()
        return (201 if gate["allowed"] else 403), {"ok": gate["allowed"],
                                                    "task": task}

def run_all(topic=None, state_dir=None):
    n = LiveNexus()
    code, health = n.handle("GET", "/api/nexus/health")
    return {"module": "wave45", "ok": True, "version": VERSION,
      "health": health, "well_known": n.well_known(),
      "endpoints": ["/api/nexus/registry",
        "/api/nexus/discover?capability=graded-evidence",
        "/api/nexus/health", "/.well-known/nexus-agi.json",
        "POST /api/nexus/agents/register",
        "POST /api/nexus/agents/heartbeat",
        "GET /api/nexus/reputation/{agent_id}",
        "POST /api/nexus/tasks/submit (awaiting_doug)"],
      "auto_send": False, "auto_merge": False, "auto_deploy": False,
      "mainnet": False,
      "loss": "Single Railway node, not decentralized; PKI next."}

def benchmark():
    n = LiveNexus(rate_limit=10000)
    checks = []
    def chk(name, cond): checks.append((name, bool(cond)))
    c, reg = n.handle("GET", "/api/nexus/registry")
    chk("registry seeds", c == 200 and reg["count"] >= 5)
    c, d = n.handle("GET", "/api/nexus/discover",
                    {"capability": "graded-evidence"})
    chk("discover top metaforge",
        d["results"] and d["results"][0]["agent_id"] == "metaforge")
    c, _ = n.handle("POST", "/api/nexus/agents/register",
        body={"agent_id": "bench-agent", "name": "Bench",
              "capabilities": ["benchmarking"], "reputation": 9999})
    chk("register caps reputation",
        c == 201 and n.registry.agents["bench-agent"]["reputation"] == 3000)
    c, _ = n.handle("POST", "/api/nexus/agents/register",
        body={"agent_id": "bad", "name": "Bad",
              "capabilities": ["x"], "api_key": "nope"})
    chk("secret rejected", c == 400)
    c, t = n.handle("POST", "/api/nexus/tasks/submit",
        body={"capability": "graded-evidence", "payload": {"q": "x"}})
    chk("task awaiting_doug",
        c == 201 and t["task"]["status"] == "awaiting_doug")
    c, t = n.handle("POST", "/api/nexus/tasks/submit",
        body={"capability": "harass them", "payload": {}})
    chk("ethics blocks", c == 403)
    passed = sum(1 for _, ok in checks if ok)
    return {"synthetic": True, "passed": passed, "total": len(checks),
            "checks": dict(checks),
            "loss": "Local benchmark; live Railway verified separately. "
                    "Single node, PKI next."}
