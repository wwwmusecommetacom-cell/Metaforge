#!/usr/bin/env python3
"""
Agents + vector memory (Doug's gifts, 2026-12-20 night).

1. huggingface/smolagents (Apache-2.0) — agent framework. MetaForge
   exposes its capabilities as conscience-gated tools an agent can
   call: deliberate, benchmark status, cycle status. Code execution
   by agents always passes the InnerVoice gate first.
2. mongodb-developer/genai-devday-notebooks — RAG/vector-search labs.
   NOTE: no LICENSE file in the clone, so ideas only, no code copied.
   Our own implementation: a local vector memory (hashing embeddings
   + cosine search) for the self-model episode journal, with a
   MongoDB Atlas Vector Search config ready for Doug's cluster.

    python3 agents_memory.py    # demo: store episodes, recall by query
"""
from __future__ import annotations

import hashlib, json, math, re


def embed(text: str, dims: int = 128) -> list[float]:
    """Deterministic hashing embedding (honest baseline, not semantic)."""
    vec = [0.0] * dims
    for word in re.findall(r"[a-z0-9']+", text.lower()):
        h = int(hashlib.md5(word.encode()).hexdigest(), 16)
        vec[h % dims] += 1.0 if (h >> 8) % 2 else -1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class VectorMemory:
    """Episode memory with cosine recall; Atlas-ready document shape."""

    def __init__(self):
        self.docs = []

    def store(self, text: str, metadata: dict | None = None):
        self.docs.append({"text": text, "embedding": embed(text),
                          "metadata": metadata or {}})
        return len(self.docs) - 1

    def recall(self, query: str, k: int = 3) -> list[dict]:
        q = embed(query)
        scored = sorted(
            ({"text": d["text"], "metadata": d["metadata"],
              "score": round(sum(a * b for a, b in
                                 zip(q, d["embedding"])), 4)}
             for d in self.docs),
            key=lambda d: -d["score"])
        return scored[:k]

    def atlas_config(self) -> dict:
        return {"index": {"type": "vectorSearch", "fields": [{
            "type": "vector", "path": "embedding",
            "numDimensions": 128, "similarity": "cosine"}]},
            "note": "create in Doug's Atlas cluster; connection string "
                    "from MONGODB_URI env, never in code"}


def metaforge_tools() -> list[dict]:
    """Conscience-gated tool definitions for smolagents-style agents."""
    from anthropic_adapter import tool_schema

    def deliberate(action: str) -> str:
        """Ask MetaForge inner voice before taking an action."""
        from inner_voice import InnerVoice
        from self_model import SelfModel
        voice = InnerVoice(SelfModel())
        return voice.explain(voice.deliberate(action))

    def recall_episodes(query: str) -> str:
        """Recall relevant MetaForge episodes from vector memory."""
        return json.dumps(DEMO_MEMORY.recall(query))

    return [tool_schema(deliberate), tool_schema(recall_episodes)]


DEMO_MEMORY = VectorMemory()
for _ep in [
    "Doug brought DeepSeek gift; integrated world model and calibrator",
    "Workspace steering improved bell curve fitness by 0.0104 over 20 seeds",
    "Bitcoin anchoring dry run; broadcast is Doug decision and wallet",
    "Ethereum cycle engine heartbeat; verified improvement rule",
    "Inner voice refused claiming consciousness in Christmas letter",
]:
    DEMO_MEMORY.store(_ep, {"source": "2026-12-20 night"})


def capability_report() -> dict:
    try:
        import smolagents
        smol = {"available": True,
                "version": getattr(smolagents, "__version__", "?")}
    except Exception as exc:
        smol = {"available": False, "reason": str(exc)[:100],
                "note": "adapter ready; pip install smolagents to run"}
    return {"smolagents": smol,
            "tools": metaforge_tools(),
            "vector_memory_demo": DEMO_MEMORY.recall(
                "what did the conscience refuse?"),
            "atlas": DEMO_MEMORY.atlas_config()}


if __name__ == "__main__":
    report = capability_report()
    print(json.dumps(report, indent=2))
    with open("agents_memory_report.json", "w") as f:
        json.dump(report, f, indent=2)
