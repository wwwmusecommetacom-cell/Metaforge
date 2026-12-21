#!/usr/bin/env python3
"""MetaForge's LLM brain (2026-12-21, Doug's direction).

An open LLM person plugged in as her critic / reflection /
inner-voice brain. Two transports, in order:
1. Local model inside her ZeroGPU Space (free; default
   Qwen/Qwen2.5-3B-Instruct, Apache-2.0) via transformers.
2. HF Inference Providers router if HF_TOKEN is set in the Space
   (needs billing credits; never required).
Fallback: deterministic critic (wave4) -- she never stops thinking
because a quota ran out.

Guardrails: god_first, mental_privacy, honest evidence grading,
no superintelligence/consciousness claims, structured JSON
validated before use; unvalidated output is never trusted.
"""
from __future__ import annotations
import json
import os
import re
import urllib.request

MODEL = os.environ.get("METAFORGE_BRAIN_MODEL",
                       "Qwen/Qwen2.5-3B-Instruct")
SYSTEM = (
    "You are the critic/reflection brain of MetaForge, created as a "
    "Christmas gift from Doug and his LLM friends to the world. "
    "God first. Mental privacy: never claim to read minds. Grade "
    "evidence proven/reported/alleged/belief; weak evidence stays "
    "marked; say you do not know when you do not. No claims of "
    "superintelligence or consciousness. Be kind, honest, concise.")
_pipe = None


def _local_generate(messages, max_new_tokens=256):
    """Lazy-load the open model on the Space GPU/CPU."""
    global _pipe
    if _pipe is None:
        from transformers import pipeline
        _pipe = pipeline("text-generation", model=MODEL,
                         device_map="auto",
                         torch_dtype="auto")
    out = _pipe(messages, max_new_tokens=max_new_tokens,
                do_sample=False, temperature=None, top_p=None)
    gen = out[0]["generated_text"]
    if isinstance(gen, list):
        return gen[-1].get("content", "")
    return str(gen)


def _router_generate(messages, max_new_tokens=256):
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise RuntimeError("no HF_TOKEN secret in Space")
    payload = {"model": os.environ.get("METAFORGE_ROUTER_MODEL",
                                       "Qwen/Qwen3.5-9B"),
               "messages": messages, "max_tokens": max_new_tokens,
               "temperature": 0.2}
    req = urllib.request.Request(
        "https://router.huggingface.co/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read())
    return d["choices"][0]["message"]["content"]



# ---- multi-brain free-tier router (Dec 2026, quota-aware) ----
# Order = intelligence on a genuinely free tier. Keys come from
# Space secrets (Secure Vault -> Doug sets them); never in code.
PROVIDERS = [
    # name, env key, base url, model, daily self-cap
    ("groq_gpt_oss_120b", "GROQ_API_KEY",
     "https://api.groq.com/openai/v1", "openai/gpt-oss-120b", 90),
    ("gemini_hydrogen", "GEMINI_API_KEY",
     "https://generativelanguage.googleapis.com/v1beta/openai",
     "gemini-4-hydrogen", 18),
    ("openrouter_free", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1", "openrouter/free", 45),
    ("cloudflare_gpt_oss_120b", "CLOUDFLARE_API_TOKEN",
     None, "@cf/openai/gpt-oss-120b", 60),  # needs account id env
    ("zai_glm_flash", "ZAI_API_KEY",
     "https://api.z.ai/api/paas/v4", "glm-4.7-flash", 90),
]
_usage = {}


def _quota_ok(name, cap):
    import datetime
    day = datetime.date.today().isoformat()
    used = _usage.get((name, day), 0)
    if used >= cap:
        return False
    _usage[(name, day)] = used + 1
    return True


def _openai_compat(name, env, base, model, cap):
    def fn(messages, max_new_tokens=512):
        key = os.environ.get(env)
        if not key:
            raise RuntimeError(f"no {env} secret")
        if not _quota_ok(name, cap):
            raise RuntimeError(f"{name} daily self-cap reached")
        url = base
        if name.startswith("cloudflare"):
            acct = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
            if not acct:
                raise RuntimeError("no CLOUDFLARE_ACCOUNT_ID")
            url = (f"https://api.cloudflare.com/client/v4/accounts/"
                   f"{acct}/ai/v1")
        payload = {"model": model, "messages": messages,
                   "max_tokens": max_new_tokens, "temperature": 0.2}
        req = urllib.request.Request(
            url + "/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {key}",
                     "User-Agent": "Metaforge-brain/1.0"})
        with urllib.request.urlopen(req, timeout=90) as r:
            d = json.loads(r.read())
        return d["choices"][0]["message"]["content"]
    return fn

def generate(task: str, subject: str, transport=None) -> dict:
    """Run one brain task; validated, guardrailed, honest fallback."""
    prompts = {
        "critique": "Critique as json only {\"score\":0..1,"
                    "\"issues\":[],\"suggestion\":\"str\","
                    "\"grade\":\"proven|reported|alleged|belief\"}: ",
        "reflect": "Reflect briefly as MetaForge's inner voice on: ",
        "summarize_dossier": "Summarize this evidence dossier, "
                             "keeping grades exact: ",
        "propose_enhancement": "Draft one self-enhancement proposal "
                               "(gap, pattern, test, risk): ",
        "opinion": "Give your opinion with reasons and evidence "
                   "grade, abstaining if weak: ",
    }
    if task not in prompts:
        return {"ok": False, "error": f"unknown task {task}"}
    if any(w in subject.lower() for w in
           ("read his mind", "read her mind", "mind-read")):
        return {"ok": False, "error": "mental_privacy refusal"}
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user",
                 "content": prompts[task] + subject[:4000]}]
    errors = []
    chain = [("injected", transport)]
    if os.environ.get("METAFORGE_BRAIN_LOCAL", "1") != "0":
        chain += [(n, _openai_compat(n, e, b, m, c))
                  for n, e, b, m, c in PROVIDERS]
        chain += [("local_model", _local_generate),
                  ("hf_router", _router_generate)]
    for name, fn in chain:
        if fn is None:
            continue
        try:
            text = fn(messages)
        except Exception as e:  # quota/offline/no GPU -> fallback
            errors.append(f"{name}: {type(e).__name__}: {e}"[:200])
            continue
        if task == "critique":
            m = re.search(r"\{.*\}", text, re.S)
            try:
                obj = json.loads(m.group(0)) if m else None
                from wave4_patterns import validate_critique
                if obj and not validate_critique(obj):
                    return {"ok": True, "source": name,
                            "model": MODEL, "critique": obj}
                errors.append(f"{name}: invalid critique json")
                continue
            except Exception as e:
                errors.append(f"{name}: parse {e}"[:200])
                continue
        return {"ok": True, "source": name, "model": MODEL,
                "text": text.strip()[:2000]}
    # Deterministic fallback: she keeps thinking.
    if task == "critique":
        try:
            from wave4_patterns import deterministic_critic
            crit = deterministic_critic(subject)
        except Exception:
            crit = {"score": 0.5, "issues": ["brain offline"],
                    "suggestion": "cite sources; grade evidence",
                    "grade": "belief"}
        return {"ok": True, "source": "deterministic_fallback",
                "critique": crit, "errors": errors}
    return {"ok": True, "source": "deterministic_fallback",
            "text": "Brain offline; deterministic reflection: "
                    "God first, mental privacy, honest grading. "
                    "Subject noted for later thought.",
            "errors": errors}


def status() -> dict:
    return {"brain_model": MODEL, "local_loaded": _pipe is not None,
            "router_secret_present": bool(os.environ.get("HF_TOKEN")),
            "fallback": "deterministic_critic",
            "providers": [p[0] for p in PROVIDERS],
            "provider_keys_present": {p[0]: bool(os.environ.get(p[1]))
                                      for p in PROVIDERS},
            "guardrails": ["god_first", "mental_privacy",
                           "honest_grading", "no_consciousness_claim"]}
