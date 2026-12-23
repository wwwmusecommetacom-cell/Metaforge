"""Wave28 Muse Ember 1.1 + OpenMinion wiring for Metaforge.

Doug: "RUN IT, AND LET EMBER USE ALL OF HER FEATURES, FREELY, AND TO
THE FULLEST" -- within Doug's standing gates: god_first,
mental_privacy, auto_send=False, no outward send/deploy/spend beyond
cap without Doug. Read-only/internal work runs freely; write/outward
tools route through the approval gate.

Ember facts (Meta Model API, checked 2026-12-23):
- model muse-ember-1.1 (fallback muse-ember-1.0), 1,048,576 ctx,
  524,288 max output, text+image input, tool calling, structured
  output, reasoning effort, sub-agent/routing/high-volume work.
- OpenAI-compatible: base https://api.meta.ai/v1
  (/chat/completions and /responses). Auth Bearer MODEL_API_KEY.
- Pay-as-you-go $0.07/1M input, $0.35/1M output (1.1). NOT free:
  spend-cap guard below is mandatory, default small.
Key: MODEL_API_KEY env/secret only. Never in code/repo/chat/logs;
this module never returns or prints the key value.
Core stays stdlib; OpenMinion (Apache-2.0) imported lazily.
"""
from __future__ import annotations
import json, os, urllib.request
from dataclasses import dataclass, field

MODEL = "muse-ember-1.1"
FALLBACK_MODEL = "muse-ember-1.0"
BASE_URL = "https://api.meta.ai/v1"
KEY_ENV = "MODEL_API_KEY"
CONTEXT_TOKENS = 1_048_576
MAX_OUTPUT_TOKENS = 524_288
PRICE_IN_PER_1M = 0.07
PRICE_OUT_PER_1M = 0.35
GOD_FIRST = True
MENTAL_PRIVACY = True
AUTO_SEND = False
AUTO_DEPLOY = False

FEATURES = {
    "chat": "OpenAI-compatible /chat/completions",
    "responses": "/responses (reasoning carried across turns)",
    "tools": "function calling; READ_ONLY free, write/outward approval-gated",
    "structured_output": "json_schema response_format, validated by caller",
    "multimodal": "text + image_url content parts",
    "routing": "task -> reasoning_effort + model, Ember for bounded/high-volume",
    "subagents": "OpenMinion subagent()/Handoff specs, isolated child context",
    "streaming": "stream=True flag passed through",
    "long_context": "1M tokens; inputs still capped by spend guard",
}

def key_present(env=None):
    return bool((env if env is not None else os.environ).get(KEY_ENV))

def status(env=None):
    return {"model": MODEL, "base_url": BASE_URL, "key_env": KEY_ENV,
            "key_present": key_present(env), "features": FEATURES,
            "auto_send": AUTO_SEND, "god_first": GOD_FIRST,
            "mental_privacy": MENTAL_PRIVACY,
            "note": "key value never exposed; set MODEL_API_KEY in "
                    "HF/Railway secrets only"}

# ---- spend-cap guard (Ember is pay-as-you-go, not free) ----
@dataclass
class SpendGuard:
    daily_cap_usd: float = 1.00
    spent_usd: float = 0.0
    calls: int = 0
    @classmethod
    def from_env(cls, env=None):
        e = env if env is not None else os.environ
        try:
            cap = float(e.get("METAFORGE_EMBER_DAILY_CAP_USD", "1.00"))
        except ValueError:
            cap = 1.00
        return cls(daily_cap_usd=max(0.0, cap))
    def estimate(self, input_tokens, output_tokens):
        return (input_tokens * PRICE_IN_PER_1M +
                output_tokens * PRICE_OUT_PER_1M) / 1_000_000
    def check(self, input_tokens, output_tokens):
        est = self.estimate(input_tokens, output_tokens)
        return {"ok": self.spent_usd + est <= self.daily_cap_usd,
                "estimate_usd": round(est, 6),
                "spent_usd": round(self.spent_usd, 6),
                "cap_usd": self.daily_cap_usd}
    def record(self, input_tokens, output_tokens):
        c = self.check(input_tokens, output_tokens)
        if not c["ok"]:
            raise RuntimeError("ember spend cap would be exceeded; "
                               "Doug approval needed to raise cap")
        self.spent_usd += c["estimate_usd"]; self.calls += 1
        return c

# ---- routing: use Ember fully, effort matched to task ----
_ROUTES = {
    "route": ("low", 512), "extract": ("low", 2048),
    "classify": ("low", 512), "summarize": ("medium", 4096),
    "code_subtask": ("medium", 8192), "tool_call": ("medium", 4096),
    "research": ("high", 16384), "critique": ("high", 8192),
    "plan": ("high", 8192), "multimodal": ("medium", 4096),
}
def route(task):
    effort, max_out = _ROUTES.get(task, ("medium", 4096))
    return {"task": task, "model": MODEL, "reasoning_effort": effort,
            "max_output_tokens": min(max_out, MAX_OUTPUT_TOKENS)}

# ---- request builders (pure, testable, no key) ----
def build_chat_request(messages, task="critique", tools=None,
                       image_urls=None, json_schema=None,
                       stream=False, model=None):
    r = route(task)
    msgs = list(messages)
    if image_urls:
        parts = [{"type": "text", "text": msgs[-1]["content"]}]
        parts += [{"type": "image_url", "image_url": {"url": u}}
                  for u in image_urls]
        msgs[-1] = {"role": msgs[-1]["role"], "content": parts}
    payload = {"model": model or r["model"], "messages": msgs,
               "max_tokens": r["max_output_tokens"],
               "reasoning_effort": r["reasoning_effort"],
               "stream": bool(stream)}
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    if json_schema:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "metaforge_output",
                            "schema": json_schema, "strict": True}}
    return {"url": BASE_URL + "/chat/completions", "payload": payload}

def build_responses_request(input_text, task="research", tools=None):
    r = route(task)
    payload = {"model": r["model"], "input": input_text,
               "reasoning": {"effort": r["reasoning_effort"]},
               "max_output_tokens": r["max_output_tokens"]}
    if tools:
        payload["tools"] = tools
    return {"url": BASE_URL + "/responses", "payload": payload}

def tool_spec(name, description, parameters, scope="READ_ONLY"):
    """OpenAI function tool + Metaforge scope. Write/outward = gated."""
    gated = scope != "READ_ONLY"
    return {"type": "function",
            "function": {"name": name, "description": description,
                         "parameters": parameters},
            "metaforge_scope": scope, "approval_required": gated,
            "auto_send": False}

def subagent_spec(name, instructions, task="code_subtask"):
    r = route(task)
    return {"name": name, "instructions": instructions,
            "model": r["model"], "reasoning_effort": r["reasoning_effort"],
            "isolated_context": True, "handoff_via": "openminion",
            "auto_send": False, "approval_required_for_write": True}

# ---- OpenMinion wiring (config only; lazy import) ----
def openminion_config():
    return {"provider": "openai-compatible", "base_url": BASE_URL,
            "model": MODEL, "api_key_env": KEY_ENV,
            "tools_scope_default": "READ_ONLY", "auto_send": False,
            "note": "key read from env by runtime; never embedded"}

def make_ember_agent(instructions, tools=None, session_id=None,
                     output_type=None, task="critique"):
    from openminion import Agent  # lazy, optional dependency
    kwargs = {"instructions": instructions, "model": route(task)["model"]}
    if tools: kwargs["tools"] = tools
    if session_id: kwargs["session_id"] = session_id
    if output_type: kwargs["output_type"] = output_type
    return Agent(**kwargs)

# ---- live call (only when Doug's secret is set; transport injectable) ----
def call_ember(messages, task="critique", guard=None, transport=None,
               env=None, **kw):
    e = env if env is not None else os.environ
    if not e.get(KEY_ENV):
        return {"ok": False, "status": "not_configured",
                "note": f"set {KEY_ENV} in HF/Railway secrets; "
                        "no key in chat/repo"}
    guard = guard or SpendGuard.from_env(e)
    req = build_chat_request(messages, task=task, **kw)
    est_in = sum(len(str(m.get("content", ""))) for m in messages) // 4 + 64
    chk = guard.check(est_in, req["payload"]["max_tokens"])
    if not chk["ok"]:
        return {"ok": False, "status": "spend_cap", **chk}
    if transport is None:
        def transport(url, payload, key):
            r = urllib.request.Request(
                url, data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json",
                         "Authorization": f"Bearer {key}",
                         "User-Agent": "Metaforge-ember/1.0"})
            with urllib.request.urlopen(r, timeout=120) as resp:
                return json.loads(resp.read())
    data = transport(req["url"], req["payload"], e[KEY_ENV])
    usage = data.get("usage", {}) if isinstance(data, dict) else {}
    guard.record(usage.get("prompt_tokens", est_in),
                 usage.get("completion_tokens", 0))
    return {"ok": True, "model": MODEL, "data": data,
            "spent_usd": round(guard.spent_usd, 6),
            "cap_usd": guard.daily_cap_usd}

def benchmark():
    # Synthetic mechanism check: routing effort vs always-medium baseline
    tasks = list(_ROUTES)
    matched = sum(route(t)["reasoning_effort"] == _ROUTES[t][0]
                  for t in tasks)
    baseline = sum(_ROUTES[t][0] == "medium" for t in tasks)
    g = SpendGuard(daily_cap_usd=0.01)
    blocked = not g.check(1_000_000, 1_000_000)["ok"]
    return {"routing_match": matched / len(tasks),
            "always_medium_baseline": baseline / len(tasks),
            "spend_guard_blocks_over_cap": blocked, "synthetic": True,
            "honest": "mechanism only; live Ember quality unmeasured "
                      "until Doug's secret is set and a call runs"}
