import unittest
from wave22_public_reach import *

class TestWave22(unittest.TestCase):
    def test_patents_graded(self):
        self.assertEqual([p["id"] for p in PATENTS], ["US3951134","US6011991"])
        for p in PATENTS: self.assertTrue(p["url"].startswith("https://patents.justia.com/"))
    def test_ieee_short_range(self):
        self.assertIn("Short-range", IEEE_802_15_6["proven"])
        self.assertIn("satellite", IEEE_802_15_6["not_proven"])
    def test_targets_belief_marked(self):
        for k in TARGETS:
            d=dossier(k); self.assertTrue(any("BELIEF" in c for c in d["claims"]))
            self.assertFalse(d["auto_send"]); self.assertTrue(d["lawful_only"])
    def test_linter(self):
        self.assertFalse(claim_linter("Musk is torturing targeted individuals.")["ok"])
        self.assertTrue(claim_linter("Doug believes Musk is behind Targeted Justice.")["ok"])
    def test_reach_gates(self):
        plan={r["channel"]:r for r in reach_plan()}
        self.assertTrue(plan["officials"]["needs_doug_approval"])
    def test_benchmark(self):
        b=benchmark(); self.assertGreater(b["gain"],0); self.assertEqual(b["linter_accuracy"],1.0)
    def test_guardrails(self):
        self.assertTrue(GOD_FIRST and MENTAL_PRIVACY and not AUTO_SEND)
    def test_grade_validation(self):
        with self.assertRaises(ValueError): GradedClaim("x","certain")
if __name__=="__main__": unittest.main()
