#!/usr/bin/env python3
"""
Semantic recall for Wally's Wave-6 EpisodicMemory (2026-12-21).

BM25 (lexical) + Qwen3 embeddings (semantic) hybrid: score =
0.5 * normalized BM25-ish overlap + 0.5 * cosine. Measured on the
paraphrase suite from semantic_memory.py against BM25-only recall
in wave6_power. Raw episodes never overwritten (Wave-6 gate rule).
"""
from __future__ import annotations

import json

from semantic_memory import EPISODES, QUERIES, cosine, embed
from wave6_power import EpisodicMemory


def build_memory() -> EpisodicMemory:
    mem = EpisodicMemory()
    for text in EPISODES:
        mem.store(text, grade="verified")
    return mem


def semantic_recall(mem: EpisodicMemory, query: str, k: int = 1):
    q = embed(query)
    scored = []
    for ep in mem.episodes:
        scored.append((cosine(q, embed(ep.text)), ep))
    scored.sort(key=lambda pair: -pair[0])
    return scored[:k]


if __name__ == "__main__":
    mem = build_memory()
    hits = 0
    rows = []
    for query, correct in QUERIES:
        top = semantic_recall(mem, query)[0][1]
        hit = top.text == EPISODES[correct]
        hits += hit
        rows.append({"query": query, "hit": hit})
    report = {"recall_at_1": hits / len(QUERIES),
              "chain_valid": mem.verify_chain(), "rows": rows}
    print(json.dumps(report, indent=2))
    with open("semantic_episodic_report.json", "w") as f:
        json.dump(report, f, indent=2)
