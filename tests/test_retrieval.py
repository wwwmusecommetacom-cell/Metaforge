import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import retrieval as rt


class TestBM25(unittest.TestCase):
    def setUp(self):
        self.index = rt.BM25Index()
        self.index.add("meta", "The meta-learner transfers operator "
                               "knowledge between domains.",
                       context="README")
        self.index.add("knapsack", "Knapsack allocation maximises value "
                                   "under a weight capacity.",
                       context="domains")
        self.index.add("grid", "Grid planning navigates around obstacles "
                               "to a goal.", context="domains")

    def test_relevant_document_ranks_first(self):
        results = self.index.search("meta-learner transfer domains")
        self.assertEqual(results[0]["doc_id"], "meta")
        self.assertIn("#", results[0]["id"])   # citation id

    def test_abstains_on_off_topic_query(self):
        outcome = self.index.search_or_abstain(
            "quantum teleportation soup recipe")
        self.assertTrue(outcome["abstained"])
        self.assertEqual(outcome["results"], [])

    def test_chunking(self):
        chunks = rt.chunk_text("para one\n\n" + "x" * 700 + "\n\npara two",
                               max_chars=200)
        self.assertGreater(len(chunks), 2)


class TestFusionAndCache(unittest.TestCase):
    def test_reciprocal_rank_fusion(self):
        fused = rt.reciprocal_rank_fusion([["a", "b", "c"], ["b", "a", "d"]])
        self.assertEqual({doc for doc, _ in fused[:2]}, {"a", "b"})

    def test_result_cache_accounting(self):
        cache = rt.ResultCache()
        calls = []
        value, hit = cache.get_or_compute(
            "task", {"generations": 40}, 7,
            lambda: calls.append(1) or {"fitness": 0.9})
        self.assertFalse(hit)
        value2, hit2 = cache.get_or_compute(
            "task", {"generations": 40}, 7, lambda: {"fitness": 0.1})
        self.assertTrue(hit2)
        self.assertEqual(value, value2)
        self.assertEqual(len(calls), 1)
        self.assertEqual(cache.summary()["hit_rate"], 0.5)


class TestHybridMemory(unittest.TestCase):
    def test_store_recall_with_citations_and_abstention(self):
        memory = rt.HybridMemory()
        memory.store("Workspace steering improved held-out fitness",
                     context="ablation")
        memory.store("Bitcoin anchoring is a dry run; broadcast is "
                     "Doug's decision", context="bitcoin")
        outcome = memory.recall("workspace steering fitness")
        self.assertFalse(outcome["abstained"])
        self.assertIn("citation", outcome["results"][0])
        self.assertTrue(
            memory.recall("underwater basket weaving championship")
            ["abstained"])


if __name__ == "__main__":
    unittest.main()
