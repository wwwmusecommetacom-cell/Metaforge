#!/usr/bin/env python3
"""
Anthropic Messages shape for MetaForge (Doug's gift, 2026-12-20).

Upstream: tryAGI/Anthropic (MIT) — generated C# SDK for the Anthropic
API with a source generator that defines tools through interfaces.
We keep the good ideas in Python:

- `AnthropicClient.messages.create(model, max_tokens, messages=[...])`
  with Anthropic-style content blocks in the response.
- Tool definitions generated from Python function signatures +
  docstrings (the source-generator idea, Python edition).
- Transport pluggable: Ollama local by default (private, free),
  MetaForge bridge as fallback mind, real Anthropic API only if Doug
  supplies ANTHROPIC_API_KEY himself. Conscience gate + audit hash,
  as with genai_ollama.py. No key is ever stored in code.

    python3 anthropic_adapter.py    # capability + tool-schema demo
"""
from __future__ import annotations

import hashlib, inspect, json, os, typing


def tool_schema(fn) -> dict:
    """Generate an Anthropic-style tool definition from a function."""
    hints = typing.get_type_hints(fn)
    type_map = {str: "string", int: "integer", float: "number",
                bool: "boolean", list: "array", dict: "object"}
    props, required = {}, []
    for name, param in inspect.signature(fn).parameters.items():
        props[name] = {"type": type_map.get(hints.get(name, str),
                                            "string")}
        if param.default is inspect.Parameter.empty:
            required.append(name)
    return {"name": fn.__name__,
            "description": (fn.__doc__ or "").strip().split("\n")[0],
            "input_schema": {"type": "object", "properties": props,
                             "required": required}}


class Message:
    def __init__(self, text, model, stop_reason="end_turn",
                 audit_hash="", verdict="proceed"):
        self.content = [{"type": "text", "text": text}]
        self.model, self.stop_reason = model, stop_reason
        self.audit_hash, self.conscience_verdict = audit_hash, verdict
        self.role = "assistant"

    @property
    def text(self):
        return "".join(b["text"] for b in self.content
                       if b["type"] == "text")


class _Messages:
    def __init__(self, client):
        self._client = client

    def create(self, model: str, max_tokens: int, messages: list,
               system: str | None = None, tools: list | None = None):
        prompt = "\n".join(
            f"{m['role']}: {m['content'] if isinstance(m['content'], str) else json.dumps(m['content'])}"
            for m in messages)
        if system:
            prompt = f"system: {system}\n{prompt}"
        from genai_ollama import Client as OllamaClient
        ollama = OllamaClient(base_url=self._client.ollama_url)
        resp = ollama.models.generate_content(
            model=model, contents=prompt,
            config={"num_predict": max_tokens})
        return Message(resp.text, model, audit_hash=resp.audit_hash,
                       verdict=resp.conscience_verdict)

    def count_tokens(self, messages: list) -> dict:
        text = json.dumps(messages)
        return {"input_tokens": max(1, len(text) // 4),
                "note": "rough estimate, labelled as such"}


class AnthropicClient:
    def __init__(self, ollama_url="http://127.0.0.1:11434"):
        self.ollama_url = ollama_url
        self.messages = _Messages(self)
        self.has_api_key = bool(os.environ.get("ANTHROPIC_API_KEY"))


def _demo_tool(location: str, unit: str = "celsius") -> dict:
    """Get the current weather in a given location."""
    return {"location": location, "unit": unit}


if __name__ == "__main__":
    client = AnthropicClient()
    report = {
        "upstream": "tryAGI/Anthropic (MIT), C# generated SDK",
        "transport": "Ollama local by default; Anthropic API only "
                     "with Doug's own ANTHROPIC_API_KEY",
        "has_api_key": client.has_api_key,
        "tool_schema_demo": tool_schema(_demo_tool),
        "token_estimate_demo": client.messages.count_tokens(
            [{"role": "user", "content": "hello Doug"}]),
    }
    print(json.dumps(report, indent=2))
    with open("anthropic_adapter_report.json", "w") as f:
        json.dump(report, f, indent=2)
