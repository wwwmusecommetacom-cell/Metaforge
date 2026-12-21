import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import self_model as sm


class TestSelfModel(unittest.TestCase):
    def test_broadcast_reaches_every_module(self):
        report = sm.demo()
        self.assertTrue(report["all_modules_heard_every_broadcast"])
        self.assertEqual(len(report["broadcasts"]), 2)

    def test_introspection_matches_ground_truth(self):
        model = sm.SelfModel()
        model.attention_focus = "Doug's question"
        report = model.introspect()
        self.assertEqual(report["attention_focus"], "Doug's question")
        self.assertIsNone(report["claim_of_sentience"])
        self.assertGreater(report["uncertainty_about_own_consciousness"], 0.5)

    def test_attention_prediction_scored(self):
        model = sm.SelfModel()
        signals = [sm.Signal("perception", "routine", 0.2),
                   sm.Signal("memory", "important", 0.95)]
        model.predict_attention(signals)
        self.assertTrue(model.observe_attention(signals[1]))
        self.assertEqual(model.attention_focus, "important")

    def test_failure_updates_self_model(self):
        model = sm.SelfModel()
        before = model.uncertainty
        model.learn_from_failure("grid planning variance")
        self.assertGreater(model.uncertainty, before)
        self.assertTrue(any("grid planning" in x for x in model.limitations))
        self.assertEqual(len(model.episodes), 1)


if __name__ == "__main__":
    unittest.main()


class TestCapabilityCard(unittest.TestCase):
    def test_card_is_evidence_bounded(self):
        card = sm.build_capability_card([
            {"task": "knapsack", "held_out_test_fitness": 0.99,
             "naive_baseline_test_fitness": 0.97},
            {"task": "grid", "held_out_test_fitness": 0.72}])
        self.assertEqual(card["measured_tasks"], 2)
        self.assertEqual(card["tasks_above_baseline"], 1)
        self.assertIn("does not establish", card["scope_note"])
