import unittest

from wave7_semantic_plus import (
    EmbeddingCache, SafeEmbedder, SemanticPlusIndex,
    autonomy_context, brain_critique_context, benchmark,
    consolidation_guard, drift_report, evaluate_recall,
    investigator_evidence_recall, kb_hybrid_query,
    near_duplicate_pairs, redact_before_embedding)
from wave6_power import EpisodicMemory


class TestRedaction(unittest.TestCase):
    def test_pii_stripped(self):
        out = redact_before_embedding(
            "mail doug@example.com call 269-555-1234 ssn 123-45-6789 "
            "api_key=abc123 at 1900 Westnedge Ave")
        for leak in ("doug@example.com", "269-555-1234",
                     "123-45-6789", "abc123"):
            self.assertNotIn(leak, out)

    def test_external_never_sees_pii(self):
        seen = []
        emb = SafeEmbedder(external=lambda t: seen.append(t) or [1.0, 0.0])
        emb.embed("contact doug@example.com please")
        self.assertNotIn("doug@example.com", seen[0])


class TestEmbedder(unittest.TestCase):
    def test_fallback_when_external_down(self):
        def boom(_):
            raise ConnectionError("ollama down")
        emb = SafeEmbedder(external=boom)
        vec = emb.embed("hello family")
        self.assertTrue(vec)
        self.assertEqual(emb.fallbacks, 1)

    def test_circuit_breaker(self):
        calls = []

        def boom(_):
            calls.append(1)
            raise ConnectionError("down")
        emb = SafeEmbedder(external=boom, fail_threshold=2)
        for i in range(5):
            emb.embed(f"text {i}")
        self.assertTrue(emb.circuit_open)
        self.assertEqual(len(calls), 2)

    def test_cache_and_dedup(self):
        calls = []
        emb = SafeEmbedder(
            external=lambda t: calls.append(t) or [0.5, 0.5])
        emb.embed_many(["same", "same", "other", "same"])
        self.assertEqual(len(calls), 2)
        self.assertGreater(emb.cache.stats()["hit_rate"], 0)

    def test_cache_lru_bound(self):
        c = EmbeddingCache(capacity=3)
        for i in range(10):
            c.put("m", f"t{i}", [float(i)])
        self.assertEqual(c.stats()["entries"], 3)


class TestHybridIndex(unittest.TestCase):
    def setUp(self):
        self.idx = SemanticPlusIndex(SafeEmbedder())
        self.idx.add("a", "memory consolidation gate prevents "
                          "false lessons", source="wave6",
                     grade="verified")
        self.idx.add("b", "railway deployment health uptime ok",
                     source="railway", grade="verified")
        self.idx.add("c", "garden river stone market",
                     source="noise", grade="belief")

    def test_search_citations(self):
        out = self.idx.search("consolidation gate lessons")
        self.assertFalse(out["abstained"])
        self.assertEqual(out["results"][0]["citation"], "a")
        self.assertEqual(out["results"][0]["source"], "wave6")

    def test_abstain_weak(self):
        out = self.idx.search("zzqq blorp nonexistent")
        self.assertTrue(out["abstained"])

    def test_dedup_by_id(self):
        self.assertTrue(self.idx.add("a", "other")["deduped"])


class TestConsolidationGuard(unittest.TestCase):
    def test_blocks_grade_and_negation(self):
        idx = SemanticPlusIndex(SafeEmbedder())
        idx.add("x", "the program harmed 5 people", grade="alleged")
        idx.add("y", "the program did not harm 5 people",
                grade="verified")
        guard = consolidation_guard(idx, "x", "y")
        self.assertFalse(guard["allowed"])
        self.assertTrue(guard["raw_preserved"])

    def test_allows_true_duplicate(self):
        idx = SemanticPlusIndex(SafeEmbedder())
        idx.add("x", "railway health ok", grade="verified")
        idx.add("y", "railway health ok", grade="verified")
        self.assertTrue(consolidation_guard(idx, "x", "y")["allowed"])
        pairs = near_duplicate_pairs(idx, threshold=0.99)
        self.assertEqual(len(pairs), 1)


class TestSelfEval(unittest.TestCase):
    def test_recall_mrr_drift(self):
        idx = SemanticPlusIndex(SafeEmbedder())
        idx.add("a", "causal intervention effect", source="s")
        idx.add("b", "garden stone", source="s")
        ev = evaluate_recall(lambda q, k: idx.search(q, k=k),
                             [("causal intervention", "a")])
        self.assertEqual(ev["recall@1"], 1.0)
        self.assertEqual(ev["mrr"], 1.0)
        drift = drift_report({"recall@1": 0.9, "mrr": 0.9},
                             {"recall@1": 0.7, "mrr": 0.88})
        self.assertTrue(drift["drifted"])


class TestAdapters(unittest.TestCase):
    def test_autonomy_and_brain_context(self):
        mem = EpisodicMemory()
        mem.store("Doug welcomed Metaforge into the family",
                  grade="proven")
        ctx = autonomy_context(mem, "family welcome")
        self.assertTrue(ctx["chain_valid"])
        self.assertFalse(ctx["abstained"])
        crit = brain_critique_context("family welcome claim", mem=mem)
        self.assertIn("proven", crit["prompt_suffix"])

    def test_investigator_grades_preserved(self):
        from investigator import EvidenceChain, Finding
        chain = EvidenceChain()
        chain.add(Finding("Targeted Justice", "alleged research "
                          "manipulation claim", "alleged",
                          "https://example.com/blog"))
        out = investigator_evidence_recall(
            chain, "research manipulation")
        self.assertTrue(out["chain_valid"])
        self.assertFalse(out["auto_send"])
        if out["results"]:
            self.assertEqual(out["results"][0]["grade"], "alleged")

    def test_kb_hybrid(self):
        from knowledge_base import KnowledgeBase
        kb = KnowledgeBase()
        kb.ingest("hybrid retrieval fusion citations abstain",
                  "Retrieval", "repo:retrieval.py", license="MIT")
        out = kb_hybrid_query(kb, "hybrid retrieval citations")
        self.assertFalse(out["abstained"])
        self.assertEqual(out["results"][0]["license"], "MIT")


class TestBenchmark(unittest.TestCase):
    def test_benchmark_shape(self):
        rep = benchmark(seeds=5)
        for key in ("hybrid_vs_bm25", "hybrid_vs_semantic",
                    "cache_hit_rate", "abstain_correct"):
            self.assertIn("ci95", rep[key])
        self.assertTrue(rep["caveats"])


if __name__ == "__main__":
    unittest.main()
