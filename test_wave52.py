import unittest, tempfile, os
import wave52_llm_lab_omega as w

CSV = "x,label\n" + "\n".join(f"{i},{'hi' if i>10 else 'lo'}" for i in range(24))
CSV_R = "x,y\n" + "\n".join(f"{i},{i*2}" for i in range(24))

class T(unittest.TestCase):
    def test_classify(self):
        r = w.run_lab(CSV, "label", "classify")
        self.assertTrue(r["ok"]); self.assertGreaterEqual(r["accuracy"], 0.8)
        self.assertEqual(r["claims"]["claims"][0]["kind"], "reported")
    def test_regress(self):
        r = w.run_lab(CSV_R, "y", "regress")
        self.assertLess(r["mae"], r["baseline_mae"]); self.assertGreater(r["r2"], 0.9)
    def test_registry(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "reg.db")
            r = w.run_lab(CSV, "label", "classify", p)
            self.assertTrue(os.path.exists(p))
    def test_omega(self):
        o = w.omega_package("food insecurity")
        self.assertEqual(o["status"], "awaiting_doug"); self.assertFalse(o["auto_send"])
        self.assertTrue(o["offline"])
    def test_gates_benchmark(self):
        b = w.benchmark(); self.assertIn("honest_loss", b)
        r = w.run(); self.assertFalse(r["network"]); self.assertFalse(r["auto_merge"])
    def test_missing_target(self):
        self.assertFalse(w.run_lab(CSV, "nope")["ok"])
    def test_trigger(self):
        import wave31_triggers as t
        r = t.run_trigger("wave52")
        self.assertTrue(r["ok"], r)
        r2 = t.run_trigger("omega food insecurity")
        self.assertTrue(r2["ok"], r2)

if __name__ == "__main__":
    unittest.main()
