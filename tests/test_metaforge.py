import random, sys, unittest
from pathlib import Path
from unittest.mock import patch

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
            bandit.update("recombine", 0.2)
            for op in ("simplify", "explore", "tune"):
                bandit.update(op, -0.05)
        rng = random.Random(0)
        picks = [bandit.choose(rng, epsilon=0.0) for _ in range(20)]
        self.assertEqual(picks.count("recombine"), 20)

    def test_evolution_improves_and_generalises(self):
        rng = random.Random(7)
        task = mf.make_tasks(rng)[0]
        result = mf.evolve(task, mf.OperatorBandit(), rng, generations=40)
        self.assertGreater(result["held_out_test_fitness"], 0.8)

    def test_sustained_low_diversity_increases_mutation_pressure(self):
        rng = random.Random(8)
        task = mf.Task("constant", "constant fitness", [], [])

        def identity(_rng, prog, _mate=None):
            return prog

        with patch.object(mf, "random_tree", return_value=("var",)), \
                patch.object(mf, "fitness", return_value=1.0), \
                patch.dict(mf.OPERATORS, {name: identity for name in mf.OPERATORS}):
            result = mf.evolve(
                task, mf.OperatorBandit(), rng, generations=3, population=40)

        self.assertTrue(
            any("low diversity" in line for line in result["reflection_log"]))


if __name__ == "__main__":
    unittest.main()
