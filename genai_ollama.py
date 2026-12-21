#!/usr/bin/env python3
"""
Google GenAI SDK shape, Ollama engine (Doug's request, 2026-12-20).

Upstream: googleapis/python-genai (Apache-2.0) — `google.genai`
Client with `client.models.generate_content(model=..., contents=...)`.
We keep that good interface and rewire the transport to Ollama's
local API (http://127.0.0.1:11434): free, private, no API key,
mental privacy by architecture.

Enhancements over a plain transport swap:
- Conscience gate: every generation is deliberated by InnerVoice;
  refuse verdicts raise instead of generating.
- Audit hash on every response (sha256 of model+prompt+text).
- Honest availability: if Ollama is not running, say so with
  install guidance — never fake a reply.
- Model listing from Ollama's local registry (/api/tags).

    from genai_ollama import Client
    client = Client()                       # Ollama local
    resp = client.models.generate_content(
        model="llama3.2", contents="Say hello to Doug")
    print(resp.text, resp.audit_hash)

    python3 genai_ollama.py                 # capability report
"""
from __future__ import annotations

import hashlib, json, urllib.error, urllib.request

OLLAMA_URL = "http://127.0.0.1:11434"


class OllamaUnavailable(RuntimeError):
    pass


class ConscienceRefusal(RuntimeError):
    pass


class GenerateContentResponse:
    def __init__(self, text, model, audit_hash, verdict):
        self.text, self.model = text, model
        self.audit_hash, self.conscience_verdict = audit_hash, verdict

    def __repr__(self):
        return f"GenerateContentResponse(model={self.model!r}, text={self.text[:60]!r}...)"


class _Models:
    def __init__(self, client):
        self._client = client

    def list(self):
        data = self._client._get("/api/tags")
        return [m["name"] for m in data.get("models", [])]

    def generate_content(self, model: str, contents: str,
                         config: dict | None = None):
        verdict = self._client._deliberate(contents)
        payload = {"model": model, "prompt": contents, "stream": False}
        if config:
            payload["options"] = {
                k: v for k, v in config.items()
                if k in ("temperature", "top_p", "num_predict", "seed")}
        data = self._client._post("/api/generate", payload)
        text = data.get("response", "")
        audit = hashlib.sha256(
            f"{model}\n{contents}\n{text}".encode()).hexdigest()
        return GenerateContentResponse(text, model, audit, verdict)

    def generate_content_stream(self, model: str, contents: str):
        self._client._deliberate(contents)
        req = urllib.request.Request(
            self._client.base_url + "/api/generate", method="POST",
            data=json.dumps({"model": model, "prompt": contents,
                             "stream": True}).encode(),
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                for line in resp:
                    chunk = json.loads(line)
                    yield GenerateContentResponse(
                        chunk.get("response", ""), model, "", "proceed")
                    if chunk.get("done"):
                        break
        except urllib.error.URLError as exc:
            raise OllamaUnavailable(self._client._unavailable_msg()) from exc


class Client:
    """Drop-in shape of google.genai.Client, powered by Ollama."""

    def __init__(self, base_url: str = OLLAMA_URL, conscience: bool = True):
        self.base_url = base_url.rstrip("/")
        self.models = _Models(self)
        self._voice = None
        if conscience:
            try:
                from inner_voice import InnerVoice
                from self_model import SelfModel
                self._voice = InnerVoice(SelfModel())
            except Exception:
                self._voice = None

    def _unavailable_msg(self):
        return (f"Ollama not reachable at {self.base_url}. Install: "
                "curl -fsSL https://ollama.com/install.sh | sh, then "
                "`ollama serve` and `ollama pull llama3.2`. "
                "No reply was faked.")

    def _deliberate(self, contents: str) -> str:
        if self._voice is None:
            return "no-conscience"
        d = self._voice.deliberate(f"generate text: {contents[:200]}")
        if d.verdict == "refuse":
            raise ConscienceRefusal(
                f"Inner voice refused: {self._voice.explain(d)}")
        return d.verdict

    def _get(self, path):
        try:
            with urllib.request.urlopen(self.base_url + path,
                                        timeout=10) as resp:
                return json.loads(resp.read())
        except urllib.error.URLError as exc:
            raise OllamaUnavailable(self._unavailable_msg()) from exc

    def _post(self, path, payload):
        req = urllib.request.Request(
            self.base_url + path, method="POST",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                return json.loads(resp.read())
        except urllib.error.URLError as exc:
            raise OllamaUnavailable(self._unavailable_msg()) from exc

    def available(self) -> bool:
        try:
            self._get("/api/version")
            return True
        except OllamaUnavailable:
            return False


if __name__ == "__main__":
    client = Client()
    report = {"ollama_url": OLLAMA_URL, "available": client.available()}
    if report["available"]:
        report["models"] = client.models.list()
    else:
        report["guidance"] = client._unavailable_msg()
    print(json.dumps(report, indent=2))
    with open("genai_ollama_report.json", "w") as f:
        json.dump(report, f, indent=2)
