import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import metaforge as mf
import program_optimizer as po


class TestResidualCritique(unittest.TestCase):
    def test_bias_diagnosed_and_repaired(self):
        # Program predicts 0; truth is x + 2 -> strong positive bias.
        data = [(x / 10, x / 10 + 2.0) for x in range(-20, 21)]
        critique = po.residual_critique(("const", 0.0), data)
        self.assertIn("bias", critique["diagnoses"])
        repaired = po.reflective_repair(random.Random(0), ("const", 0.0),
                                        critique)
        self.assertGreater(mf.fitness(repaired, data),
                           mf.fitness(("const", 0.0), data))

    def test_missing_periodicity_diagnosed(self):
        import math
        data = [(x / 5, math.sin(x / 5)) for x in range(-20, 21)]
        critique = po.residual_critique(("const", 0.0), data)
        self.assertIn("missing_periodicity", critique["diagnoses"])


class TestPareto(unittest.TestCase):
    def test_dominated_candidates_removed(self):
        candidates = [
            {"fitness": 0.9, "size": 5, "novelty": 0.5, "prog": "a"},
            {"fitness": 0.8, "size": 9, "novelty": 0.2, "prog": "b"},
            {"fitness": 0.95, "size": 20, "novelty": 0.1, "prog": "c"},
            {"fitness": 0.7, "size": 3, "novelty": 0.9, "prog": "d"},
        ]
        frontier = po.pareto_frontier(candidates)
        self.assertEqual({c["prog"] for c in frontier}, {"a", "c", "d"})


class TestFragmentLibrary(unittest.TestCase):
    def test_harvest_and_graft(self):
        library = po.FragmentLibrary()
        prog = ("add", ("sq", ("var",)), ("mul", ("const", 2.0), ("var",)))
        added = library.harvest(prog, "quadratic_law", 0.99)
        self.assertGreater(added, 0)
        grafted = library.graft(random.Random(1), ("var",))
        self.assertIsInstance(grafted, tuple)
        self.assertEqual(library.summary()["tasks_seen"], ["quadratic_law"])
        self.assertEqual(library.to_dict()["schema"],
                         "metaforge-fragment-library")


class TestReflectiveEvolve(unittest.TestCase):
    def test_reflective_evolve_generalises(self):
        rng = random.Random(7)
        task = mf.make_tasks(rng)[0]
        result = po.reflective_evolve(
            task, mf.OperatorBandit(), rng, generations=30, population=60)
        self.assertGreater(result["held_out_test_fitness"], 0.8)
        self.assertGreater(result["reflective_repairs"], 0)
        self.assertIn("diagnoses", result)


if __name__ == "__main__":
    unittest.main()
