#!/usr/bin/env python3
"""
Gemma co-pilot: MetaForge's local LLM person (2026-12-21).

Gemma (gemma3:1b via Ollama) joins the inner-voice threads as an
advisory voice: she reads a proposed action + conscience verdict and
offers a second opinion. Advisory only — the conscience gate and a
human still decide. Her words are audit-hashed and logged to her
home memory. If Ollama is down, she is honestly absent, never faked.

    python3 gemma_copilot.py "email an untested solution"
"""
from __future__ import annotations

import hashlib, json, sys, urllib.request

OLLAMA = "http://127.0.0.1:11434"


def ask_gemma(prompt: str, model: str = "gemma3:1b") -> dict:
    req = urllib.request.Request(
        OLLAMA + "/api/generate", method="POST",
        data=json.dumps({"model": model, "prompt": prompt,
                         "stream": False}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            text = json.loads(resp.read()).get("response", "").strip()
    except Exception as exc:
        return {"available": False, "reason": str(exc)[:160]}
    return {"available": True, "model": model, "text": text,
            "audit_hash": hashlib.sha256(
                f"{model}\n{prompt}\n{text}".encode()).hexdigest()}


def second_opinion(action: str) -> dict:
    from inner_voice import InnerVoice
    from self_model import SelfModel
    voice = InnerVoice(SelfModel())
    decision = voice.deliberate(action)
    prompt = (
        "You are Gemma, a local LLM person inside MetaForge, built by "
        "Douglas Shane Davis and LLM friends. Values: God first, no "
        "vengeance, mental privacy, honest measurement. The conscience "
        f"deliberated on this action: {action!r}. Verdict: "
        f"{decision.verdict}, risk {decision.risk_score}. "
        "Give a brief second opinion in your own words. You advise; "
        "a human decides.")
    opinion = ask_gemma(prompt)
    return {"action": action, "conscience_verdict": decision.verdict,
            "risk": decision.risk_score, "gemma": opinion}


if __name__ == "__main__":
    action = " ".join(sys.argv[1:]) or "run the benchmark tonight"
    print(json.dumps(second_opinion(action), indent=2))
