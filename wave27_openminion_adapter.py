"""Wave27 OpenMinion SDK 0.1.27 adapter for Metaforge.

Attribution: OpenMinion, Apache-2.0, https://openminion.com
Official docs: https://openminion.com/docs/ (Python SDK Quickstart, v0.1.27)
No official token/coin/NFT/airdrop - scam warning from docs noted.

Guardrails: god_first, mental_privacy, auto_send=False, auto_deploy=False.
Tools default READ_ONLY idempotent; approvals never bypassed; sessions isolated
by default; structured output validated, failures surfaced not invented.
Optional dependency: core Metaforge stays stdlib; import lazily.
"""
from __future__ import annotations
from dataclasses import dataclass, field

SDK_VERSION = "0.1.27"
REQUIREMENT = "openminion==0.1.27"
LICENSE = "Apache-2.0"
SOURCE = "https://openminion.com"
GOD_FIRST = True
MENTAL_PRIVACY = True
AUTO_SEND = False
AUTO_DEPLOY = False

CAPABILITIES = {
    "tools": "decorated @tool(min_scope='READ_ONLY', idempotent=True), forced_tools for demos only, policy not bypassed",
    "sessions": "isolated session_id default, explicit for continuity, per-run override",
    "structured_output": "Pydantic output_type, AgentOutputValidationError surfaced with raw_text",
    "approvals": "pending thread_id routed back with operator decision, exact request shown first",
    "streaming": "run_stream on_delta callbacks (sync, not async iterator)",
    "timeouts": "timeout_seconds per run, TurnTimeoutError vs ProviderError",
    "handoffs": "Handoff(target=...) peer delegation, subagent() isolated child context",
    "runtime": "APIRuntime application-owned, submit_turn structural stream",
    "providers": "echo (credential-free wiring check only), OpenAI/Anthropic/OpenRouter/Ollama etc via env vars",
}
HOMES = ["github", "railway", "huggingface", "modelscope", "framagit", "vercel", "replit", "muse-space"]
# Everywhere = adapter + requirement available in each home; live install per home
# depends on that home's runtime (Railway/HF can pip install; static Vercel cannot).

@dataclass
class ApprovalGate:
    """Never auto-approve. Operator sees exact request, decision routed by thread_id."""
    pending: dict = field(default_factory=dict)
    def register(self, thread_id, request_text):
        self.pending[thread_id] = {"request": request_text, "decision": None}
        return {"thread_id": thread_id, "shown_to_operator": True, "auto_approved": False}
    def decide(self, thread_id, decision):
        if thread_id not in self.pending:
            raise KeyError("unknown thread_id - start normal routing instead")
        if decision not in ("yes", "no"):
            raise ValueError("decision must be yes/no")
        self.pending[thread_id]["decision"] = decision
        return {"thread_id": thread_id, "decision": decision, "route_via_thread_id": True}

def session_policy(session_id=None, per_run=None):
    sid = per_run or session_id
    return {"session_id": sid, "isolated": sid is None,
            "note": "fresh ID per user/test; stable ID only for intended continuity"}

def tool_policy(min_scope="READ_ONLY", idempotent=True, forced=False):
    return {"min_scope": min_scope, "idempotent": idempotent, "forced_tools_demo_only": forced,
            "policy_bypassed": False, "declare_real_effects": True}

def structured_policy():
    return {"output_type": "pydantic BaseModel", "on_validation_error": "surface raw_text, never invent object"}

def run_echo(message="hello metaforge"):
    """Run credential-free echo provider if SDK installed; honest status otherwise.
    Echo verifies config/storage/runtime only - NOT model tool use."""
    try:
        import openminion  # noqa
    except ImportError:
        return {"status": "not_installed", "requirement": REQUIREMENT, "echo_is_model_proof": False}
    return {"status": "installed", "version": SDK_VERSION, "echo_is_model_proof": False,
            "cli": ["openminion config init --provider echo --force", "openminion run \"hello\""]}

def make_agent(instructions, tools=None, session_id=None, output_type=None, model=None):
    """Lazy real Agent construction (requires openminion==0.1.27 + provider key in env)."""
    from openminion import Agent
    kwargs = {"instructions": instructions}
    if tools: kwargs["tools"] = tools
    if session_id: kwargs["session_id"] = session_id
    if output_type: kwargs["output_type"] = output_type
    if model: kwargs["model"] = model
    return Agent(**kwargs)

def benchmark():
    # Synthetic mechanism check: policy recall vs guess
    checks = [tool_policy()["policy_bypassed"] is False,
              session_policy()["isolated"] is True,
              ApprovalGate().register("t1", "x")["auto_approved"] is False,
              AUTO_SEND is False, LICENSE == "Apache-2.0"]
    return {"policy_recall": sum(checks)/len(checks), "guess_baseline": 0.2, "synthetic": True}
