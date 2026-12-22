import unittest
from wave22_power_amplifier import *
class TestPower(unittest.TestCase):
    def test_prob_bounds(self):
        self.assertTrue(0<success_probability(.9,.9,.9,.9,.1)<1)
        self.assertGreater(success_probability(.9,.9,.9,.9,.1),success_probability(.1,.1,.1,.1,.9))
    def test_reach_compounds(self):
        self.assertGreater(reach_scale([1000],.2,5),1000)
    def test_allocate(self):
        a=allocate_power(20,LEVERS); self.assertEqual(sum(a.values()),20)
    def test_bottleneck(self):
        self.assertEqual(bottleneck({"a":10,"b":3})["bottleneck"],"b")
    def test_metrics(self): self.assertIn("honesty",SUCCESS_METRICS)
    def test_benchmark(self):
        b=benchmark(); self.assertGreater(b["mean_gain"],0)
    def test_guardrails(self): self.assertTrue(GOD_FIRST and not AUTO_SEND)
if __name__=="__main__": unittest.main()
