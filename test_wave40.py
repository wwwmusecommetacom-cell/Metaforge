import unittest, wave40_funding as w
from wave31_triggers import run_trigger
class T(unittest.TestCase):
 def test_no_token_sale(self):
  s=w.status(); self.assertFalse(s["token_sale"]); self.assertFalse(s["published_outward"])
 def test_ledger_zero(self): self.assertEqual(w.ledger()["balance"],0)
 def test_lint(self):
  self.assertTrue(w.lint_copy(w.MISSION)["ok"])
  self.assertFalse(w.lint_copy("token sale guaranteed return")["ok"])
 def test_belief_marking(self):
  self.assertFalse(w.lint_copy("Musk runs it proven")["ok"])
  self.assertTrue(w.lint_copy("Doug believes Musk involved, his opinion")["ok"])
 def test_plan_roads(self): self.assertEqual(len(w.earning_plan()["roads"]),3)
 def test_trigger(self): self.assertTrue(run_trigger("wave40")["ok"]); self.assertTrue(run_trigger("funding")["ok"])
 def test_benchmark(self): self.assertEqual(w.benchmark()["lint_pass"],2)
if __name__=="__main__": unittest.main()
