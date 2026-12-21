#!/usr/bin/env python3
"""
Retrieval without embeddings (enhancement wave, 2026-12-21).

The cookbooks assume vector databases; MetaForge is stdlib-only, so this
module preserves the *architecture* with honest classical substitutes:

  * BM25 ranking from scratch (the workhorse behind most search engines)
  * Hybrid fusion with the existing hashing-embedding VectorMemory via
    reciprocal-rank fusion (Anthropic contextual-retrieval pattern:
    lexical + semantic signals beat either alone)
  * Contextual chunking: each chunk carries a short document-context
    preamble at ingest, and returns a citation id -- generation must
    cite ids, and citation precision is measurable
  * Corrective retrieval with abstention: if the best score is below a
    threshold, say "I don't know" instead of hallucinating a match.
    Abstention is an honest-measurement feature.
  * Semantic-cache substitute: exact/normalised-hash cache keyed on
    task+config, with hit-rate accounting.

Use cases inside MetaForge: recalling past episodes, solver fragments,
research notes and collaboration briefs. Standard library only;
patterns reimplemented from scratch (see RESEARCH_SOURCES.md).

    python3 retrieval.py    # demo over MetaForge's own docs
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

_TOKEN = re.compile(r"[a-z0-9']+")
_STOPWORDS = frozenset(
    "a an and are as at be by do does for from how in is it of on or "
    "the to what when where which who why with".split())


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in _STOPWORDS]


def chunk_text(text: str, max_chars: int = 600, overlap: int = 80) -> list[str]:
    """Split text into overlapping chunks on paragraph boundaries."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, current = [], ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= max_chars:
            current = f"{current}\n\n{para}" if current else para
        else:
            if current:
                chunks.append(current)
            while len(para) > max_chars:
                chunks.append(para[:max_chars])
                para = para[max_chars - overlap:]
            current = para
    if current:
        chunks.append(current)
    return chunks


class BM25Index:
    """Okapi BM25 over an in-memory corpus, with citation ids."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs: list[dict] = []          # {id, text, context, tokens}
        self.doc_freq: Counter = Counter()
        self.avg_len = 0.0

    def add(self, doc_id: str, text: str, context: str = "") -> int:
        """Ingest a document as contextual chunks; returns chunk count."""
        chunks = chunk_text(text) or [text]
        for i, chunk in enumerate(chunks):
            # Contextual preamble: what document/section this came from.
            preamble = f"[{context}] " if context else ""
            tokens = tokenize(preamble + chunk)
            self.docs.append({"id": f"{doc_id}#{i}", "doc_id": doc_id,
                              "text": chunk, "context": context,
                              "tokens": tokens,
                              "term_freq": Counter(tokens)})
            for term in set(tokens):
                self.doc_freq[term] += 1
        total = sum(len(d["tokens"]) for d in self.docs)
        self.avg_len = total / max(1, len(self.docs))
        return len(chunks)

    def _idf(self, term: str) -> float:
        n_docs = len(self.docs)
        df = self.doc_freq.get(term, 0)
        return math.log(1 + (n_docs - df + 0.5) / (df + 0.5))

    def search(self, query: str, k: int = 5) -> list[dict]:
        terms = tokenize(query)
        scored = []
        for doc in self.docs:
            score = 0.0
            doc_len = len(doc["tokens"]) or 1
            for term in terms:
                tf = doc["term_freq"].get(term, 0)
                if not tf:
                    continue
                denom = tf + self.k1 * (1 - self.b
                                        + self.b * doc_len / (self.avg_len or 1))
                score += self._idf(term) * tf * (self.k1 + 1) / denom
            if score > 0:
                scored.append({"id": doc["id"], "doc_id": doc["doc_id"],
                               "score": round(score, 4),
                               "text": doc["text"],
                               "context": doc["context"]})
        scored.sort(key=lambda r: r["score"], reverse=True)
        return scored[:k]

    def search_or_abstain(self, query: str, k: int = 5,
                          min_score: float = 1.0) -> dict:
        """Corrective retrieval: abstain rather than return weak matches."""
        results = self.search(query, k=k)
        terms = set(tokenize(query))
        coverage = 0.0
        if results and terms:
            top_terms = set(tokenize(results[0]["text"]
                                     + " " + results[0]["context"]))
            coverage = len(terms & top_terms) / len(terms)
        if not results or results[0]["score"] < min_score or coverage < 0.34:
            return {"abstained": True, "results": [],
                    "reason": "no chunk scored above the relevance "
                              "threshold; honest answer is 'not in memory'"}
        return {"abstained": False, "results": results, "reason": None}


def reciprocal_rank_fusion(rankings: list[list[str]],
                           rrf_k: int = 60) -> list[tuple[str, float]]:
    """Fuse ranked id lists (lexical + embedding) into one ranking."""
    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] += 1.0 / (rrf_k + rank)
    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)


class HybridMemory:
    """BM25 + hashing-embedding memory with citations and abstention.

    Wraps agents_memory.VectorMemory (hashing embeddings) and BM25Index;
    fusion via reciprocal-rank fusion. Every hit carries a citation id.
    """

    def __init__(self):
        from agents_memory import VectorMemory

        self.bm25 = BM25Index()
        self.vectors = VectorMemory()
        self._counter = 0

    def store(self, text: str, context: str = "",
              metadata: dict | None = None) -> str:
        self._counter += 1
        doc_id = f"mem-{self._counter}"
        self.bm25.add(doc_id, text, context=context)
        self.vectors.store(text, metadata={"doc_id": doc_id,
                                           **(metadata or {})})
        return doc_id

    def recall(self, query: str, k: int = 5,
               min_bm25_score: float = 0.5) -> dict:
        lexical = self.bm25.search(query, k=k * 2)
        if not lexical or lexical[0]["score"] < min_bm25_score:
            return {"abstained": True, "results": [],
                    "reason": "nothing in memory matches well enough"}
        semantic = self.vectors.recall(query, k=k * 2)
        lexical_ids = [r["id"] for r in lexical]
        semantic_ids = []
        by_doc = {r["doc_id"]: r for r in lexical}
        for hit in semantic:
            doc_id = (hit.get("metadata") or {}).get("doc_id")
            # Map semantic doc hits onto their best lexical chunk id.
            match = next((r["id"] for r in lexical
                          if r["doc_id"] == doc_id), None)
            if match:
                semantic_ids.append(match)
        fused = reciprocal_rank_fusion([lexical_ids, semantic_ids])
        by_id = {r["id"]: r for r in lexical}
        results = [{"citation": doc_id, "fusion_score": round(score, 5),
                    "bm25_score": by_id[doc_id]["score"],
                    "text": by_id[doc_id]["text"],
                    "context": by_id[doc_id]["context"]}
                   for doc_id, score in fused[:k] if doc_id in by_id]
        return {"abstained": False, "results": results, "reason": None}


class ResultCache:
    """Normalised-hash cache for expensive deterministic runs.

    Key = hash of (task, config, seed). Hit/miss accounting makes the
    saving measurable instead of assumed.
    """

    def __init__(self):
        self._store: dict[str, object] = {}
        self.hits = 0
        self.misses = 0

    @staticmethod
    def key(task: str, config: dict, seed: int) -> str:
        payload = json.dumps({"task": task, "config": config, "seed": seed},
                             sort_keys=True, default=str)
        return hashlib.sha256(payload.encode()).hexdigest()[:24]

    def get_or_compute(self, task: str, config: dict, seed: int, compute):
        key = self.key(task, config, seed)
        if key in self._store:
            self.hits += 1
            return self._store[key], True
        self.misses += 1
        value = compute()
        self._store[key] = value
        return value, False

    def summary(self) -> dict:
        total = self.hits + self.misses
        return {"entries": len(self._store), "hits": self.hits,
                "misses": self.misses,
                "hit_rate": round(self.hits / total, 4) if total else 0.0}


def demo() -> dict:
    index = BM25Index()
    root = Path(__file__).parent
    for name in ("README.md", "COLLABORATION.md", "CONSCIOUSNESS.md",
                 "RESEARCH_NOTES.md"):
        path = root / name
        if path.exists():
            index.add(name, path.read_text(encoding="utf-8"), context=name)
    queries = [
        "how does the meta-learner transfer between domains",
        "what are the rules about consciousness claims",
        "quantum teleportation recipe for soup",
    ]
    report = {"chunks": len(index.docs), "queries": []}
    for query in queries:
        outcome = index.search_or_abstain(query, k=3, min_score=1.0)
        report["queries"].append({
            "query": query, "abstained": outcome["abstained"],
            "top": [{"citation": r["id"], "score": r["score"]}
                    for r in outcome["results"]]})
        print(f"\nQ: {query}")
        if outcome["abstained"]:
            print(f"  abstained: {outcome['reason']}")
        for r in outcome["results"]:
            print(f"  [{r['id']}] score {r['score']}: {r['text'][:100]}...")
    return report


if __name__ == "__main__":
    demo()
