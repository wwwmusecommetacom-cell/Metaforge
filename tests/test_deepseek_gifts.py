import random, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import deepseek_gifts as dg


class TestDeepSeekGifts(unittest.TestCase):
    def test_world_model_plans_over_learned_transitions(self):
        self.assertEqual(dg.demo()["world_plan"], ["search", "unlock"])

    def test_grounder_extracts_domain_and_constraint(self):
        spec = dg.LanguageGrounder().parse(
            "Find the shortest path with at most 12 edges")
        self.assertEqual(spec["domain"], "graph")
        self.assertEqual(spec["constraints"],
                         [{"kind": "upper", "value": 12.0}])

    def test_causal_skeleton_finds_chain(self):
        rng = random.Random(7)
        data = []
        for _ in range(800):
            a = rng.randint(0, 1)
            b = a if rng.random() < 0.9 else 1 - a
            c = b if rng.random() < 0.9 else 1 - b
            data.append({"a": a, "b": b, "c": c})
        edges = dg.CausalDiscovery().skeleton(data, ["a", "b", "c"])["edges"]
        self.assertIn(("a", "b"), edges)
        self.assertIn(("b", "c"), edges)
        self.assertNotIn(("a", "c"), edges)

    def test_calibrator_interval_contains_confidence(self):
        cal = dg.Calibrator()
        for ok in (True, True, False, True):
            cal.update("grid", "explore", ok, predicted=0.7)
        lo, hi = cal.interval("grid", "explore")
        self.assertLessEqual(lo, cal.confidence("grid", "explore"))
        self.assertLessEqual(cal.confidence("grid", "explore"), hi)


if __name__ == "__main__":
    unittest.main()
