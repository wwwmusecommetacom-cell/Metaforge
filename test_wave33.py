import unittest
from wave33_enhanced_autonomy import *
class T(unittest.TestCase):
 def test_energy(self):
  e=EnergyBudget(energy=10); self.assertTrue(e.tired()); self.assertGreater(e.rest(),0); self.assertFalse(e.spend(999))
 def test_priority_dependency(self):
  g=GoalManager(); g.add_goal("b","critical",dependencies=["a"]); g.add_goal("a","low")
  self.assertEqual(g.next_open().action,"a")
 def test_no_auto_external(self):
  c=EnhancedAutonomyController(); r=c.request_external("deploy","urgent critical")
  self.assertFalse(r["auto_execute"]); self.assertEqual(r["status"],"awaiting_doug")
  self.assertEqual(c.approvals.auto_approve_if_safe(),0); self.assertEqual(len(c.approvals.waiting()),1)
 def test_step_sim(self):
  r=EnhancedAutonomyController().run_simulated(2); self.assertEqual(r["ticks"],24); self.assertGreater(r["completed"],0)
 def test_benchmark(self): self.assertEqual(benchmark()["priority_first_rate"],1.0)
 def test_stdlib(self):
  import wave33_enhanced_autonomy as m; src=open(m.__file__).read()
  self.assertNotIn("sklearn",src.split('"""')[2]); self.assertNotIn("numpy",src.split('"""')[2])
if __name__=="__main__": unittest.main()
