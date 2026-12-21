import random, sys, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))
import adapters, ai_collaborator, curriculum, dashboard
from metaforge import OperatorBandit
from self_model import build_capability_card


class TestContextualBandit(unittest.TestCase):
    def test_context_specific_preference_learned(self):
        bandit = OperatorBandit()
        # In context A, "explore" pays; in context B, "tune" pays.
        for _ in range(300):
            bandit.update("explore", 0.2, contexts=["A"])
            bandit.update("tune", -0.05, contexts=["A"])
            bandit.update("tune", 0.2, contexts=["B"])
            bandit.update("explore", -0.05, contexts=["B"])
            bandit.update("recombine", -0.05, contexts=["A", "B"])
            bandit.update("simplify", -0.05, contexts=["A", "B"])
        rng = random.Random(0)
        picks_a = [bandit.choose(rng, epsilon=0.0, contexts=["A"])
                   for _ in range(20)]
        picks_b = [bandit.choose(rng, epsilon=0.0, contexts=["B"])
                   for _ in range(20)]
        self.assertGreater(picks_a.count("explore"), 15)
        self.assertGreater(picks_b.count("tune"), 15)

    def test_adaptive_epsilon_stays_bounded(self):
        bandit = OperatorBandit()
        for _ in range(2000):
            bandit.update("explore", -0.1)
        self.assertLessEqual(bandit.epsilon, 0.35)
        self.assertGreaterEqual(bandit.epsilon, 0.05)


class TestCurriculum(unittest.TestCase):
    def test_difficulty_rises_on_success_falls_on_failure(self):
        adapter = curriculum.DifficultyAdapter(difficulty=0.5)
        adapter.update(0.99)
        self.assertGreater(adapter.difficulty, 0.5)
        adapter2 = curriculum.DifficultyAdapter(difficulty=0.5)
        adapter2.update(0.1)
        self.assertLess(adapter2.difficulty, 0.5)

    def test_generated_polynomial_task_tracks_difficulty(self):
        low = curriculum.make_polynomial_task(random.Random(1), 0.1)
        high = curriculum.make_polynomial_task(random.Random(1), 0.9)
        self.assertIn("difficulty 0.10", low.description)
        self.assertIn("difficulty 0.90", high.description)


class TestAutomationOutputs(unittest.TestCase):
    REPORT = {"results": [
        {"task": "alpha", "description": "d1", "held_out_test_fitness": 0.9},
        {"task": "beta", "description": "d2", "held_out_test_fitness": 0.5,
         "naive_baseline_test_fitness": 0.4}]}

    def test_brief_names_weakest_first(self):
        brief = ai_collaborator.build_brief(self.REPORT)
        self.assertLess(brief.index("beta"), brief.index("alpha"))
        self.assertIn("Ground rules", brief)

    def test_dashboard_renders(self):
        html = dashboard.build_dashboard(self.REPORT)
        self.assertIn("alpha", html)
        self.assertIn("<svg", html)


class TestMeasuredSelfModel(unittest.TestCase):
    def test_capability_card_reports_only_observed_task_evidence(self):
        card = build_capability_card([
            {"task": "allocation", "held_out_test_fitness": 0.9,
             "naive_baseline_test_fitness": 0.8},
            {"task": "curve", "held_out_test_fitness": 0.7},
        ])
        self.assertEqual(card["measured_tasks"], 2)
        self.assertEqual(card["baseline_comparisons"], 1)
        self.assertEqual(card["tasks_above_baseline"], 1)
        self.assertIn("does not establish general intelligence", card["scope_note"])

    def test_capability_card_rejects_non_finite_scores(self):
        with self.assertRaises(ValueError):
            build_capability_card([
                {"task": "bad", "held_out_test_fitness": float("nan")}
            ])

    def test_optional_adapters_use_import_names_not_distribution_names(self):
        available_modules = {"ribs", "pyglove"}
        with patch("adapters.importlib.util.find_spec",
                   side_effect=lambda module: object()
                   if module in available_modules else None):
            report = adapters.capability_report()
        self.assertEqual(report["pyribs"]["module"], "ribs")
        self.assertTrue(report["pyribs"]["available"])
        self.assertEqual(report["PyGlove"]["module"], "pyglove")
        self.assertTrue(report["PyGlove"]["available"])


if __name__ == "__main__":
    unittest.main()
