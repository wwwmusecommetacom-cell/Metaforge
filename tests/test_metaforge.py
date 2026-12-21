import random, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import metaforge as mf


class TestMetaForge(unittest.TestCase):
    def test_evaluate_known_program(self):
        prog = ("add", ("sq", ("var",)), ("const", 1.0))  # x^2 + 1
        self.assertAlmostEqual(mf.evaluate(prog, 3.0), 10.0)

    def test_protected_division_never_crashes(self):
        prog = ("pdiv", ("var",), ("const", 0.0))
        self.assertEqual(mf.evaluate(prog, 5.0), 5.0)

    def test_bandit_learns_to_prefer_rewarding_operator(self):
        bandit = mf.OperatorBandit()
        for _ in range(50):
            bandit.update("crossover", 0.2)
            for op in ("simplify", "subtree_mutation", "const_tuning"):
                bandit.update(op, -0.05)
        rng = random.Random(0)
        picks = [bandit.choose(rng, epsilon=0.0) for _ in range(20)]
        self.assertEqual(picks.count("crossover"), 20)

    def test_evolution_improves_and_generalises(self):
        rng = random.Random(7)
        task = mf.make_tasks(rng)[0]
        result = mf.evolve(task, mf.OperatorBandit(), rng, generations=40)
        self.assertGreater(result["held_out_test_fitness"], 0.8)


if __name__ == "__main__":
    unittest.main()
