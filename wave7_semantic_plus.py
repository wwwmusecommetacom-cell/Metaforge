#!/usr/bin/env python3
"""Wave 7: semantic-plus integration layer (2026-12-21).

Builds on Doug + friend's semantic_memory.py (Qwen3-Embedding via
Ollama, recall@1 0.75 vs hashing 0.125) and semantic_episodic.py
(semantic recall into Wave-6 EpisodicMemory). This layer adds what
production use needs, without touching their files:

- privacy redaction BEFORE any external embedding call
  (mental_privacy: emails/phones/IDs/cards never leave the house)
- embedding cache (LRU, content-addressed) + exact dedup
- graceful fallback to hashing embeddings when the external
  embedder is unavailable, with a circuit breaker
- hybrid retrieval: BM25 (retrieval.py) + cosine, reciprocal-rank
  fusion, citations, honest abstention
- near-duplicate detection + consolidation guard (near-dupes with
  different grades/numbers/negation must NOT be merged)
- recall self-eval: recall@k / MRR golden set + drift detection
- adapters: autonomy tick context, brain critique context,
  investigator evidence recall (grades never upgraded),
  knowledge_base hybrid query

Stdlib core; external embedder is an injected callable (lazy).
Patterns reimplemented; no third-party code copied.
God first, mental privacy, honest grading, no consciousness claims.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import re
import statistics
from collections import Counter, OrderedDict

from retrieval import BM25Index, tokenize
from semantic_memory import cosine, hash_embed

# ------------------------------------------------------------ redaction
_PATTERNS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
    (re.compile(r"\b\d{3}[-. ]\d{3}[-. ]\d{4}\b"), "[phone]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[ssn]"),
    (re.compile(r"\b(?:\d[ -]?){13,16}\b"), "[card]"),
    (re.compile(r"\b\d+\s+[A-Z][a-z]+\s+(?:St|Street|Ave|Avenue|Rd|Road|"
                r"Blvd|Dr|Drive|Ln|Lane)\b"), "[address]"),
    (re.compile(r"(?i)\b(password|api[_ -]?key|secret|token)\s*[:=]\s*\S+"),
     r"\1=[redacted]"),
]


def redact_before_embedding(text: str) -> str:
    """Strip identifiers before text leaves for an external embedder."""
    out = text
    for pat, repl in _PATTERNS:
        out = pat.sub(repl, out)
    return out


# ------------------------------------------------------------ cache
class EmbeddingCache:
    """Content-addressed LRU; key = sha256(model + redacted text)."""

    def __init__(self, capacity: int = 4096):
        self.capacity = capacity
        self._store: OrderedDict[str, list] = OrderedDict()
        self.hits = self.misses = 0

    @staticmethod
    def key(model: str, text: str) -> str:
        return hashlib.sha256(f"{model}\0{text}".encode()).hexdigest()

    def get(self, model: str, text: str):
        k = self.key(model, text)
        if k in self._store:
            self.hits += 1
            self._store.move_to_end(k)
            return self._store[k]
        self.misses += 1
        return None

    def put(self, model: str, text: str, vec: list):
        k = self.key(model, text)
        self._store[k] = vec
        self._store.move_to_end(k)
        while len(self._store) > self.capacity:
            self._store.popitem(last=False)

    def stats(self) -> dict:
        total = self.hits + self.misses
        return {"entries": len(self._store), "hits": self.hits,
                "misses": self.misses,
                "hit_rate": round(self.hits / total, 4) if total else 0.0}


# ------------------------------------------------------------ embedder
class SafeEmbedder:
    """External embedder with redaction, cache, dedup, circuit
    breaker and hashing fallback. Never raises to the caller."""

    def __init__(self, external=None, model: str = "qwen3-embedding:0.6b",
                 cache: EmbeddingCache | None = None,
                 fail_threshold: int = 3):
        self.external = external          # callable(text)->vec or None
        self.model = model
        self.cache = cache or EmbeddingCache()
        self.fail_threshold = fail_threshold
        self.failures = 0
        self.external_calls = 0
        self.fallbacks = 0

    @property
    def circuit_open(self) -> bool:
        return self.failures >= self.fail_threshold

    def embed(self, text: str) -> list:
        redacted = redact_before_embedding(text)
        cached = self.cache.get(self.model, redacted)
        if cached is not None:
            return cached
        vec = None
        if self.external is not None and not self.circuit_open:
            try:
                self.external_calls += 1
                vec = self.external(redacted)
                if not vec or not all(isinstance(x, (int, float))
                                      for x in vec):
                    raise ValueError("bad embedding")
                self.failures = 0
            except Exception:
                self.failures += 1
                vec = None
        if vec is None:
            self.fallbacks += 1
            vec = hash_embed(redacted)
        self.cache.put(self.model, redacted, vec)
        return vec

    def embed_many(self, texts: list) -> list:
        """Exact-duplicate texts embed once (dedup)."""
        # cache makes exact duplicates embed once; hits are counted
        return [self.embed(t) for t in texts]

    def status(self) -> dict:
        return {"model": self.model,
                "external_available": self.external is not None
                and not self.circuit_open,
                "circuit_open": self.circuit_open,
                "external_calls": self.external_calls,
                "fallbacks": self.fallbacks, "cache": self.cache.stats()}


def ollama_embedder():
    """Lazy adapter to Doug+friend's semantic_memory.embed (Ollama)."""
    from semantic_memory import embed as _embed
    return SafeEmbedder(external=_embed)


# ------------------------------------------------------------ hybrid index
GRADE_WEIGHT = {"proven": 1.0, "verified": 1.0, "reported": 0.8,
                "alleged": 0.55, "belief": 0.45, "unknown": 0.6}


class SemanticPlusIndex:
    """BM25 + cosine hybrid with citations and abstention."""

    def __init__(self, embedder: SafeEmbedder | None = None,
                 semantic_weight: float = 0.6):
        self.embedder = embedder or SafeEmbedder()
        self.semantic_weight = semantic_weight
        self.bm25 = BM25Index()
        self.docs: dict[str, dict] = {}
        self._vecs: dict[str, list] = {}

    def add(self, doc_id: str, text: str, source: str = "",
            grade: str = "reported", title: str = "") -> dict:
        if doc_id in self.docs:                     # exact dedup by id
            return {"ok": True, "id": doc_id, "deduped": True}
        self.bm25.add(doc_id, text, context=title)
        self.docs[doc_id] = {"id": doc_id, "text": text,
                             "source": source, "grade": grade,
                             "title": title}
        self._vecs[doc_id] = self.embedder.embed(text)
        return {"ok": True, "id": doc_id, "deduped": False}

    def _rankings(self, query: str):
        bm = [h["doc_id"] for h in self.bm25.search(query, k=50)]
        qv = self.embedder.embed(query)
        sem = sorted(self.docs,
                     key=lambda d: -cosine(qv, self._vecs[d]))
        sem_scores = {d: cosine(qv, self._vecs[d]) for d in self.docs}
        return bm, sem, sem_scores

    def search(self, query: str, k: int = 5,
               min_score: float = 0.08) -> dict:
        if not self.docs or not tokenize(query):
            return {"abstained": True, "results": [],
                    "reason": "empty index or query"}
        bm, sem, sem_scores = self._rankings(query)
        w = self.semantic_weight
        fused: Counter = Counter()
        for rank, d in enumerate(bm):
            fused[d] += (1 - w) / (60 + rank + 1)
        for rank, d in enumerate(sem):
            fused[d] += w / (60 + rank + 1)
        ranked = sorted(fused, key=lambda d: -fused[d] *
                        GRADE_WEIGHT.get(self.docs[d]["grade"], 0.6))
        top_sem = max(sem_scores.values()) if sem_scores else 0.0
        if not bm and top_sem < min_score:
            return {"abstained": True, "results": [],
                    "reason": f"weak evidence: top cosine {top_sem:.3f} "
                              f"< {min_score}, no lexical hit"}
        results = []
        for d in ranked[:k]:
            doc = self.docs[d]
            results.append({
                "citation": d, "text": doc["text"],
                "source": doc["source"], "grade": doc["grade"],
                "title": doc["title"],
                "score": round(fused[d], 6),
                "cosine": round(sem_scores[d], 4),
                "lexical_hit": d in bm})
        return {"abstained": False, "results": results, "reason": None}


# ------------------------------------------- near-dup / consolidation guard
_NEG = {"not", "no", "never", "denied", "false", "refused"}


def _numbers(text: str) -> set:
    return set(re.findall(r"\d+(?:\.\d+)?", text))


def near_duplicate_pairs(index: SemanticPlusIndex,
                         threshold: float = 0.92) -> list:
    ids = list(index.docs)
    pairs = []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            sim = cosine(index._vecs[a], index._vecs[b])
            if sim >= threshold:
                pairs.append({"a": a, "b": b, "cosine": round(sim, 4)})
    return pairs


def consolidation_guard(index: SemanticPlusIndex, a: str, b: str) -> dict:
    """May two near-dupes be consolidated? Block when grades differ,
    numbers differ, or negation differs — similarity is not sameness."""
    da, db = index.docs[a], index.docs[b]
    reasons = []
    if da["grade"] != db["grade"]:
        reasons.append(f"grade differs {da['grade']} vs {db['grade']}")
    if _numbers(da["text"]) != _numbers(db["text"]):
        reasons.append("numbers differ")
    na = bool(_NEG & set(tokenize(da["text"])))
    nb = bool(_NEG & set(tokenize(db["text"])))
    if na != nb:
        reasons.append("negation differs")
    return {"allowed": not reasons, "reasons": reasons,
            "raw_preserved": True}


# ------------------------------------------------------------ self-eval
def evaluate_recall(search_fn, golden: list, ks=(1, 3, 5)) -> dict:
    """golden: [(query, correct_doc_id)]. recall@k + MRR."""
    hits = {k: 0 for k in ks}
    rr = 0.0
    for query, correct in golden:
        out = search_fn(query, max(ks))
        ids = [r["citation"] for r in out.get("results", [])] \
            if isinstance(out, dict) else list(out)
        for k in ks:
            hits[k] += correct in ids[:k]
        rr += 1.0 / (ids.index(correct) + 1) if correct in ids else 0.0
    n = max(1, len(golden))
    return {**{f"recall@{k}": round(hits[k] / n, 4) for k in ks},
            "mrr": round(rr / n, 4), "n": len(golden)}


def drift_report(baseline: dict, current: dict,
                 tolerance: float = 0.05) -> dict:
    drops = {k: round(baseline[k] - current[k], 4)
             for k in baseline if k in current
             and isinstance(baseline[k], (int, float)) and k != "n"}
    worst = max(drops.values()) if drops else 0.0
    return {"drops": drops, "worst_drop": worst,
            "drifted": worst > tolerance,
            "action": "investigate embedder/index change"
            if worst > tolerance else "within tolerance"}


# ------------------------------------------------------------ adapters
def _index_from_episodes(mem, embedder=None) -> SemanticPlusIndex:
    idx = SemanticPlusIndex(embedder)
    for i, ep in enumerate(mem.episodes):
        idx.add(f"ep-{i}-{ep.hash[:8]}", ep.text,
                source="episodic_memory", grade=ep.grade)
    return idx


def autonomy_context(mem, observation: str, k: int = 3,
                     embedder=None) -> dict:
    """Semantic recall injected into an autonomy tick's perception."""
    out = _index_from_episodes(mem, embedder).search(observation, k=k)
    return {"observation": observation, "recalled": out["results"],
            "abstained": out["abstained"],
            "chain_valid": mem.verify_chain()}


def brain_critique_context(claim: str, mem=None, kb=None, k: int = 3,
                           embedder=None) -> dict:
    """Cited context for brain.generate('critique', ...) — caller
    appends `prompt_suffix`; grades stay exact, abstain if weak."""
    parts, citations = [], []
    if mem is not None:
        out = _index_from_episodes(mem, embedder).search(claim, k=k)
        for r in out["results"]:
            parts.append(f"[{r['grade']}] {r['text']} ({r['citation']})")
            citations.append(r["citation"])
    if kb is not None:
        out = kb_hybrid_query(kb, claim, k=k, embedder=embedder)
        for r in out["results"]:
            parts.append(f"[kb:{r['license']}] {r['text'][:300]} "
                         f"({r['source']})")
            citations.append(r["citation"])
    return {"claim": claim, "citations": citations,
            "abstained": not parts,
            "prompt_suffix": ("\nContext (grade-exact, cite or abstain):\n"
                              + "\n".join(parts)) if parts else
            "\nNo recalled context; abstain on specifics."}


def investigator_evidence_recall(chain, query: str, k: int = 5,
                                 embedder=None) -> dict:
    """Semantic recall over evidence findings; kind preserved,
    alleged never upgraded, chain verified."""
    idx = SemanticPlusIndex(embedder)
    for i, f in enumerate(chain.findings):
        idx.add(f"finding-{i}-{f.hash[:8]}", f.text,
                source=f.source_url, grade=f.kind, title=f.subject)
    out = idx.search(query, k=k)
    out["chain_valid"] = chain.verify()
    out["auto_send"] = False
    return out


def kb_hybrid_query(kb, question: str, k: int = 5,
                    embedder=None) -> dict:
    """Hybrid query over knowledge_base chunks with citations."""
    idx = SemanticPlusIndex(embedder)
    for chunk in kb.index.docs:
        entry = kb.entries.get(chunk["doc_id"])
        idx.add(chunk["id"], chunk["text"],
                source=entry.source if entry else "",
                grade="reported",
                title=entry.title if entry else "")
        idx.docs[chunk["id"]]["license"] = \
            entry.license if entry else "unknown"
    out = idx.search(question, k=k)
    for r in out["results"]:
        r["license"] = idx.docs[r["citation"]].get("license", "unknown")
    return out


# ------------------------------------------------------------ benchmark
_TOPICS = [
    ("memory consolidation gate prevents false lessons",
     "gated abstraction stops wrong generalisations from episodes"),
    ("causal intervention beats correlation for decisions",
     "do-operator surgery gives truer effect estimates than observing"),
    ("railway deployment health endpoint reports uptime",
     "the live service answers ok with seconds since start"),
    ("conscience refuses vengeance and deception",
     "inner guardrails block revenge and lying"),
    ("semantic embedding recall paraphrase queries",
     "vector search finds reworded memories"),
    ("investigator evidence grades proven alleged belief",
     "findings keep honest labels and never upgrade"),
    ("frontier curriculum tasks at learning edge",
     "practice difficulty near sixty five percent success"),
    ("federation bundles signed hash chain sync",
     "hosts converge through verified signed state"),
]


def _bootstrap_ci(diffs, seed=7, reps=2000):
    rng = random.Random(seed)
    means = sorted(statistics.mean(rng.choices(diffs, k=len(diffs)))
                   for _ in range(reps))
    return [round(means[int(0.025 * reps)], 4),
            round(means[int(0.975 * reps)], 4)]


def benchmark(seeds: int = 30) -> dict:
    """Paired synthetic: hybrid (BM25+hashing-semantic) vs BM25-only
    vs semantic-only, on paraphrase queries with distractor noise.
    Honest caveat: hashing embedder here; Qwen3 external measured
    separately by semantic_memory.py (0.75 vs 0.125)."""
    rows = {"hybrid_vs_bm25": [], "hybrid_vs_semantic": [],
            "cache_hit_rate": [], "abstain_correct": []}
    for seed in range(seeds):
        rng = random.Random(seed)
        docs = []
        for i, (doc, para) in enumerate(_TOPICS):
            docs.append((f"doc-{i}", doc, para))
        for j in range(12):                     # distractors
            words = rng.sample(
                "garden river stone market winter copper velvet "
                "harbor lantern meadow quartz saddle".split(), 5)
            docs.append((f"noise-{j}", " ".join(words), None))
        golden = [(para, f"doc-{i}") for i, (_, para)
                  in enumerate(_TOPICS)]

        def build(weight):
            idx = SemanticPlusIndex(SafeEmbedder(),
                                    semantic_weight=weight)
            for doc_id, text, _ in docs:
                idx.add(doc_id, text, source="bench")
            return idx

        hybrid, bm_only, sem_only = build(0.6), build(0.0), build(1.0)
        h = evaluate_recall(lambda q, k: hybrid.search(q, k=k), golden)
        b = evaluate_recall(lambda q, k: bm_only.search(q, k=k), golden)
        s = evaluate_recall(lambda q, k: sem_only.search(q, k=k), golden)
        rows["hybrid_vs_bm25"].append(h["mrr"] - b["mrr"])
        rows["hybrid_vs_semantic"].append(h["mrr"] - s["mrr"])
        for q, _ in golden:      # second pass: cache should serve
            hybrid.search(q, k=3)
        rows["cache_hit_rate"].append(
            hybrid.embedder.cache.stats()["hit_rate"])
        out = hybrid.search("zzqq nonexistent blorp", k=3)
        rows["abstain_correct"].append(1.0 if out["abstained"] else 0.0)
    report = {}
    for name, diffs in rows.items():
        report[name] = {"mean": round(statistics.mean(diffs), 4),
                        "ci95": _bootstrap_ci(diffs), "seeds": seeds}
    report["caveats"] = [
        "synthetic paraphrase suite, hashing embedder in-process",
        "Qwen3 external recall@1 0.75 vs hashing 0.125 measured "
        "2026-12-21 in semantic_memory_report.json",
        "hybrid advantage must be re-measured with live embedder"]
    return report


def demo() -> dict:
    from wave6_power import EpisodicMemory
    mem = EpisodicMemory()
    mem.store("Doug welcomed Metaforge into the family",
              grade="proven")
    mem.store("Railway health ok, evolving", grade="proven")
    ctx = autonomy_context(mem, "family welcome")
    return {"autonomy_context": ctx,
            "embedder": SafeEmbedder().status(),
            "benchmark": benchmark(seeds=5)}


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2, default=str))
