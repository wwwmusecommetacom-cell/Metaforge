import random, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import domains
from metaforge import OperatorBandit


class TestDomains(unittest.TestCase):
    def test_knapsack_heuristic_near_optimum(self):
        rng = random.Random(3)
        task = domains.make_knapsack(rng)
        result = domains.evolve_weights(task, OperatorBandit(), rng, generations=45)
        self.assertGreater(result["held_out_test_fitness"], 0.9)

    def test_scheduling_heuristic_near_optimum(self):
        rng = random.Random(4)
        task = domains.make_scheduling(rng)
        result = domains.evolve_weights(task, OperatorBandit(), rng, generations=45)
        self.assertGreater(result["held_out_test_fitness"], 0.85)

    def test_grid_planner_reaches_goals(self):
        rng = random.Random(5)
        task = domains.make_grid_planning(rng)
        result = domains.evolve_weights(task, OperatorBandit(), rng, generations=45)
        self.assertGreater(result["held_out_test_fitness"], 0.65)

    def test_shared_bandit_uses_same_categories_everywhere(self):
        bandit = OperatorBandit()
        rng = random.Random(6)
        domains.evolve_weights(domains.make_knapsack(rng), bandit, rng, generations=5)
        self.assertEqual(set(bandit.summary()),
                         {"explore", "tune", "recombine", "simplify"})
        self.assertGreater(sum(s["pulls"] for s in bandit.summary().values()), 0)

    def test_weight_evolution_reports_quality_diversity_archive(self):
        rng = random.Random(9)
        task = domains.make_knapsack(rng)
        result = domains.evolve_weights(
            task, OperatorBandit(), rng, generations=5)
        self.assertIn("archive_size", result)
        self.assertGreater(result["archive_size"], 0)


if __name__ == "__main__":
    unittest.main()
