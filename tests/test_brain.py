import os, unittest
os.environ['METAFORGE_BRAIN_LOCAL']='0'
from brain import generate, status


class Brain(unittest.TestCase):
    def test_critique_injected(self):
        t = lambda m: ('{"score":0.4,"issues":["unverified"],'
                       '"suggestion":"cite registry","grade":"alleged"}')
        r = generate("critique", "claimed degrees", transport=t)
        self.assertTrue(r["ok"]); self.assertEqual(r["source"], "injected")
        self.assertEqual(r["critique"]["grade"], "alleged")

    def test_invalid_then_fallback(self):
        r = generate("critique", "x", transport=lambda m: "no json")
        # local/router will also fail offline in test env or be slow;
        # either validated output or deterministic fallback is honest
        self.assertTrue(r["ok"])
        self.assertIn("critique", r)

    def test_mental_privacy(self):
        self.assertFalse(generate("opinion", "read his mind")["ok"])

    def test_status(self):
        s = status(); self.assertIn("Qwen", s["brain_model"])


if __name__ == "__main__":
    unittest.main()
