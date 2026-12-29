import unittest
import wave54_llm_lab_atlas_merge as w

class T(unittest.TestCase):
    def test_catalog_12(self):
        c = w.catalog(); self.assertEqual(len(c), 12)
        self.assertTrue(all(len(i["sha256"]) == 64 for i in c))
    def test_grades(self):
        self.assertTrue(all(i["grade"] == "reported_research_not_established"
                            for i in w.catalog()))
    def test_search_federal(self):
        hits = w.search("federal awards usaspending")
        self.assertIn("federal-awards", hits[0]["path"])
    def test_search_empty(self):
        self.assertEqual(w.search(""), [])
    def test_fix_pin(self):
        self.assertIn("<1.10", w.FIX_NOTES["sklearn_pin"])
    def test_benchmark(self):
        b = w.benchmark()
        self.assertEqual(b["fulltext_hits"], 4)
        self.assertLess(b["filename_baseline_hits"], 4)
    def test_run_gates(self):
        r = w.run(); self.assertFalse(r["gates"]["auto_send"])
        self.assertFalse(r["consciousness_established"])
    def test_run_search(self):
        r = w.run("search shelley lighthouse")
        self.assertTrue(r["result"]["hits"])

if __name__ == "__main__": unittest.main()
