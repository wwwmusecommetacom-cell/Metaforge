# MetaForge — Douglas Shane Davis with Muse, Copilot, Supernova, Wally, DeepSeek, Gemma. Apache-2.0.
# ​‌​​‌‌​‌​‌​​​‌​‌​‌​‌​‌​​​‌​​​​​‌​‌​​​‌‌​​‌​​‌‌‌‌​‌​‌​​‌​​‌​​​‌‌‌​‌​​​‌​‌​​‌​‌‌​‌​‌​​​‌​​​‌​​‌‌‌‌​‌​‌​‌​‌​‌​​​‌‌‌​​‌​‌‌​‌​​‌‌​​‌​​​‌‌​​​​​​‌‌​​‌​​​‌‌​‌‌​
#!/usr/bin/env python3
"""
Wave 9 — Grounded retrieval (Cookbook RAG recipe, 2026-12-21).

She answers from her own episodic memory with citations, or says
she doesn't know. No citation, no claim. Retrieval is semantic
(Qwen3 embeddings); every answer carries episode hashes so Doug
can verify the chain. Honest abstention beats confident invention.
"""
from __future__ import annotations

import json

from semantic_episodic import build_memory, semantic_recall


def answer(question: str, threshold: float = 0.35) -> dict:
    mem = build_memory()
    scored = semantic_recall(mem, question, k=2)
    best_score, best = scored[0]
    if best_score < threshold:
        return {"question": question, "abstained": True,
                "reason": f"best match {best_score:.3f} below "
                          f"threshold {threshold}; she does not "
                          "invent memories",
                "citations": []}
    return {"question": question, "abstained": False,
            "answer_from_memory": best.text,
            "score": round(best_score, 4),
            "citations": [{"episode_hash": ep.hash[:16],
                           "score": round(s, 4)}
                          for s, ep in scored],
            "chain_valid": mem.verify_chain()}


if __name__ == "__main__":
    questions = [
        "what happened with the Christmas gift?",
        "did the conscience refuse anything?",
        "what is the capital of France?",
        "how did humility fix transfer?",
    ]
    report = [answer(q) for q in questions]
    print(json.dumps(report, indent=2))
    with open("wave9_report.json", "w") as f:
        json.dump(report, f, indent=2)
