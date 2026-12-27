import sqlite3, tempfile, unittest
from pathlib import Path
import wave53_atlas as w

class T(unittest.TestCase):
    def test_ledger(self):
        s = w.seeded_ledger().reflect()
        self.assertEqual(s["evidence_count"], 5)
        self.assertFalse(s["consciousness_established"])
    def test_evidence_validation(self):
        with self.assertRaises(ValueError): w.Evidence("", "x")
        with self.assertRaises(ValueError): w.Evidence("a", "x", 2)
    def test_reflect(self):
        r = w.reflect(w.ReflectionInput("t", "c", 0.7))
        self.assertEqual(len(r["counterquestions"]), 3)
        self.assertIn("Reproduce", r["falsification_test"])
    def test_conscience_block(self):
        self.assertEqual(w.conscience_review("hack account")["verdict"], "block")
    def test_conscience_flag(self):
        self.assertEqual(w.conscience_review("publish post")["verdict"],
                         "flag_for_human_review")
    def test_conscience_approve(self):
        r = w.conscience_review("summarize notes", True, True)
        self.assertEqual(r["verdict"], "approve")
        self.assertFalse(r["execution_performed"])
    def test_registry(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"r.sqlite3"; con = sqlite3.connect(p)
            con.execute("CREATE TABLE experiments (name TEXT, accuracy REAL)")
            con.execute("INSERT INTO experiments VALUES ('iris',0.93)")
            con.commit(); con.close()
            r = w.review_registry(str(p))
            self.assertEqual(r["experiments_reviewed"], 1)
    def test_run_gates(self):
        r = w.run()
        self.assertFalse(r["gates"]["auto_send"])
        self.assertFalse(r["consciousness_established"])
        self.assertEqual(r["result"]["benchmark"]["conscience_accuracy"], 1.0)

if __name__ == "__main__": unittest.main()
