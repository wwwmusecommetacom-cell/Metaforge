"""Wave 55: OpenMinion brain + security audit delta from Atlas.

Doug direction: pull latest wwwclaudeanthropiccom-cloud/stunning-octo-couscous
and push to ours (Metaforge). Delta since wave54: atlas/openminion_brain.py
(OpenMinion Agent facade, tools=[] disabled, credentials stay in OpenMinion
config), atlas/security_audit.py (authorization-gated low-impact HTTP header
posture checks), docs, requirements-openminion.txt (openminion==0.1.27).
Stdlib port, credited. Gates false, network off by default, remote targets
blocked without explicit authorization. Consciousness NOT established.
"""
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

GATES = {"auto_send": False, "auto_merge": False, "auto_deploy": False,
         "auto_spend": False, "network": False, "status": "awaiting_doug"}
CREDIT = "Doug Atlas (wwwclaudeanthropiccom-cloud/stunning-octo-couscous)"
OPENMINION_PIN = "openminion==0.1.27"
DEFAULT_INSTRUCTIONS = (
    "You are the language-model reasoning backend for Metaforge/Atlas. "
    "Separate facts, allegations, inference, unknowns. Never invent "
    "citations or actions. No tools in this integration. Lawful, "
    "authorized, non-destructive work only. Consciousness not established.")

@dataclass(frozen=True)
class BrainResult:
    text: str
    session_id: str | None = None
    run_id: str | None = None
    backend: str = "openminion"
    def to_dict(self): return asdict(self)

class OpenMinionBrain:
    """Narrow adapter; tools=[] explicitly, keys stay in OpenMinion config."""
    def __init__(self, *, config_path=None, agent_id=None,
                 session_id="metaforge-openminion-brain",
                 instructions=DEFAULT_INSTRUCTIONS, timeout_seconds=120.0,
                 agent_factory: Callable[..., Any] | None = None):
        if not session_id.strip(): raise ValueError("session_id must not be empty")
        if not instructions.strip(): raise ValueError("instructions must not be empty")
        if not 1.0 <= timeout_seconds <= 600.0:
            raise ValueError("timeout_seconds must be between 1 and 600")
        self.config_path = str(Path(config_path).expanduser()) if config_path else None
        self.agent_id, self.session_id = agent_id, session_id.strip()
        self.instructions, self.timeout_seconds = instructions, timeout_seconds
        self._agent_factory = agent_factory

    def _factory(self):
        if self._agent_factory is not None: return self._agent_factory
        try:
            from openminion import Agent
        except ImportError as exc:
            raise RuntimeError(
                "OpenMinion not installed. Install: "
                "python -m pip install -r requirements-openminion.txt") from exc
        return Agent

    def generate(self, prompt):
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt must be a non-empty string")
        if len(prompt) > 50_000:
            raise ValueError("prompt exceeds the 50,000-character safety limit")
        with self._factory()(config_path=self.config_path,
                             agent_id=self.agent_id,
                             session_id=self.session_id,
                             instructions=self.instructions, tools=[]) as agent:
            result = agent.run(prompt, timeout_seconds=self.timeout_seconds)
        text = str(getattr(result, "text", "")).strip()
        if not text: raise RuntimeError("OpenMinion returned an empty response")
        return BrainResult(text, getattr(result, "session_id", None),
                           getattr(result, "run_id", None))

# --- security audit: pure header posture + authorization gate ---
def normalize_url(value):
    value = (value or "").strip()
    value = value if "://" in value else "https://" + value
    p = urlsplit(value)
    if p.scheme.lower() not in {"http", "https"} or not p.hostname:
        raise ValueError("only valid HTTP(S) URLs are supported")
    if p.username is not None or p.password is not None:
        raise ValueError("embedded URL credentials are prohibited")
    return p

def require_authorization(host, authorized=False):
    if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
        return "loopback-only"
    if not authorized:
        raise PermissionError(
            "remote target blocked; assess only systems you own or have "
            "explicit permission to assess")
    return "user-asserted-authorized-remote"

def audit_headers(url, headers):
    """Pure function: findings from an already-fetched header dict. No network."""
    p = normalize_url(url)
    h = {k.lower(): str(v) for k, v in (headers or {}).items()}
    findings = []
    def add(fid, sev, title, fix):
        findings.append({"finding_id": fid, "severity": sev,
                         "title": title, "recommendation": fix})
    if p.scheme == "https" and not h.get("strict-transport-security"):
        add("HSTS-MISSING", "MEDIUM", "HSTS missing", "Stage HSTS after verifying subdomains.")
    if not h.get("content-security-policy"):
        add("CSP-MISSING", "MEDIUM", "Content-Security-Policy missing", "Test restrictive CSP report-only first.")
    if not h.get("x-frame-options") and "frame-ancestors" not in h.get("content-security-policy", "").lower():
        add("FRAME-GUARD-MISSING", "LOW", "Frame restriction missing", "Set frame-ancestors policy.")
    if h.get("x-content-type-options", "").lower() != "nosniff":
        add("NOSNIFF-MISSING", "LOW", "X-Content-Type-Options missing", "Set nosniff.")
    if "referrer-policy" not in h:
        add("REFERRER-POLICY-MISSING", "LOW", "Referrer-Policy missing", "Consider strict-origin-when-cross-origin.")
    if "permissions-policy" not in h:
        add("PERMISSIONS-POLICY-MISSING", "INFO", "Permissions-Policy missing", "Disable unused browser features.")
    return findings

def benchmark():
    # Matched synthetic header sets: audit vs always-ok baseline.
    good = {"strict-transport-security": "max-age=31536000",
            "content-security-policy": "default-src 'self'; frame-ancestors 'none'",
            "x-content-type-options": "nosniff",
            "referrer-policy": "strict-origin-when-cross-origin",
            "permissions-policy": "camera=()"}
    cases = [("https://example.test/", good, 0),
             ("https://example.test/", {}, 6),
             ("http://127.0.0.1/", {"x-content-type-options": "nosniff"}, 4)]
    audit_hits = sum(len(audit_headers(u, h)) == exp for u, h, exp in cases)
    baseline_hits = sum(0 == exp for _, _, exp in cases)
    return {"cases": len(cases), "audit_exact": audit_hits,
            "always_ok_baseline_exact": baseline_hits,
            "loss": "synthetic headers only; no live scan run, network gated"}

def run(topic=None, state_dir=None):
    t = (topic or "").strip()
    if t.startswith("audit "):
        # Header dict not available via chat; gate check only, no network.
        p = normalize_url(t[6:].strip())
        scope = require_authorization(p.hostname or "")
        result = {"target": p.hostname, "scope": scope,
                  "note": "network gated; use audit_headers with fetched headers"}
    elif t == "brain":
        result = {"pin": OPENMINION_PIN, "tools": [],
                  "credentials": "OpenMinion config only, never chat/repo",
                  "echo_verified": "openminion 0.1.27 echo hello (Dec 27)"}
    else:
        result = {"benchmark": benchmark(), "pin": OPENMINION_PIN,
                  "delta": ["openminion_brain", "security_audit",
                            "docs OPENMINION_BRAIN/SECURITY_AUDIT"]}
    return {"ok": True, "kind": "wave55_openminion_security",
            "credit": CREDIT, "result": result, "gates": GATES,
            "consciousness_established": False,
            "reply": "Wave55: OpenMinion brain (tools off) + security audit "
                     "merged, gated, awaiting Doug."}
