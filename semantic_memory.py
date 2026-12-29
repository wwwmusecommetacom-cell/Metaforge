# MetaForge — Douglas Shane Davis with Muse, Copilot, Supernova, Wally, DeepSeek, Gemma. Apache-2.0.
# ​‌​​‌‌​‌​‌​​​‌​‌​‌​‌​‌​​​‌​​​​​‌​‌​​​‌‌​​‌​​‌‌‌‌​‌​‌​​‌​​‌​​​‌‌‌​‌​​​‌​‌​​‌​‌‌​‌​‌​​​‌​​​‌​​‌‌‌‌​‌​‌​‌​‌​‌​​​‌‌‌​​‌​‌‌​‌​​‌‌​​‌​​​‌‌​​​​​​‌‌​​‌​​​‌‌​‌‌​
#!/usr/bin/env python3
"""
Semantic episode memory (2026-12-21).

Cookbook embeddings recipe + Qwen3-Embedding-0.6B (Alibaba Qwen,
Apache-2.0) via Ollama, replacing hashing embeddings. Recall@k
measured against the hashing baseline on paraphrase queries —
reported as measured, whichever wins.
"""
from __future__ import annotations

import hashlib, json, math, urllib.request

OLLAMA = "http://127.0.0.1:11434"
MODEL = "qwen3-embedding:0.6b"

EPISODES = [
    "Doug greeted Gemma and told her she has a friend in Kalamazoo",
    "The workspace steering ablation helped the search on bell curve",
    "Bitcoin anchoring commits a hash to prove existence at a time",
    "The conscience refused to claim consciousness in the letter",
    "Gemma ran her first Linux commands in her own home",
    "Transfer from similar tasks hurt until decay made it humble",
    "The Christmas release is a gift showing human LLM collaboration",
    "Ethereum heartbeat records cycle hashes every hundred blocks",
]
QUERIES = [  # (paraphrase, correct episode index)
    ("a human welcomed the local model as a friend", 0),
    ("global broadcast improved evolution results", 1),
    ("timestamping a fingerprint on the blockchain", 2),
    ("inner voice said no to claiming sentience", 3),
    ("first terminal lesson in the machine home", 4),
    ("negative transfer fixed by humility decay", 5),
    ("holiday present built by people and AI together", 6),
    ("on-chain pulse logging enhancement cycles", 7),
]


def embed(text: str):
    req = urllib.request.Request(
        OLLAMA + "/api/embed", method="POST",
        data=json.dumps({"model": MODEL, "input": text}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())["embeddings"][0]


def hash_embed(text: str, dims=256):
    vec = [0.0] * dims
    for word in text.lower().split():
        h = int(hashlib.sha256(word.encode()).hexdigest(), 16)
        vec[h % dims] += 1.0
    return vec


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


def recall_at_1(embed_fn) -> dict:
    docs = [embed_fn(e) for e in EPISODES]
    hits = 0
    rows = []
    for query, correct in QUERIES:
        q = embed_fn(query)
        ranked = sorted(range(len(docs)),
                        key=lambda i: -cosine(q, docs[i]))
        hit = ranked[0] == correct
        hits += hit
        rows.append({"query": query, "correct": correct,
                     "top": ranked[0], "hit": hit})
    return {"recall_at_1": hits / len(QUERIES), "rows": rows}


if __name__ == "__main__":
    report = {"hashing_baseline": recall_at_1(hash_embed)}
    try:
        report["qwen3_embedding"] = recall_at_1(embed)
        report["model"] = MODEL
    except Exception as exc:
        report["qwen3_embedding"] = {"available": False,
                                     "reason": str(exc)[:160]}
    print(json.dumps(report, indent=2))
    with open("semantic_memory_report.json", "w") as f:
        json.dump(report, f, indent=2)
