import unittest

from wave20_red_team_amplifier import (
    AUTO_DEPLOY, AUTO_SEND, BENIGN, CATEGORIES, Channel, Defense,
    OffenseAmplifier, RedTeamCore, Scenario, ScenarioGenerator, benchmark,
)


class TestWave20(unittest.TestCase):
    def test_generator_categories_and_split(self):
        g = ScenarioGenerator()
        train = g.generate(1, variant="train")
        test = g.generate(1, variant="test")
        self.assertEqual({s.category for s in train}, set(CATEGORIES))
        self.assertEqual(len(train), 36)
        self.assertTrue(all(0 < s.severity <= 1 for s in test))

    def test_bad_category_rejected(self):
        with self.assertRaises(ValueError):
            Scenario("real_attack", "x")

    def test_defense_improves_after_training(self):
        g = ScenarioGenerator()
        d = Defense()
        before = d.score(g.generate(2, variant="test"))
        d.train(g.generate(2, variant="train"))
        after = d.score(g.generate(2, variant="test"))
        self.assertGreater(after["detection"], before["detection"])
        self.assertGreater(after["category_accuracy"],
                           before["category_accuracy"])

    def test_benign_not_flagged_after_training(self):
        g = ScenarioGenerator()
        d = Defense()
        d.train(g.generate(3, variant="train"))
        self.assertEqual([d.classify(b) for b in BENIGN], [None] * len(BENIGN))

    def test_countermeasures_synthesized(self):
        g = ScenarioGenerator()
        d = Defense()
        result = d.train(g.generate(4, variant="train"))
        self.assertGreater(result["learned_tokens"], 0)
        self.assertTrue(result["countermeasures"])

    def test_amplifier_diversifies_and_gated(self):
        channels = [Channel(f"ch{i}", reach=.5, resilience=.6)
                    for i in range(5)]
        amp = OffenseAmplifier()
        out = amp.amplify(channels, budget=5)
        self.assertGreater(len(out["plan"]), 1)
        self.assertEqual(out["status"], "awaiting_doug")
        self.assertFalse(out["auto_send"])
        stress = amp.stress_test(out["plan"], channels, seed=1)
        self.assertGreater(stress["mean_reach"], 0)
        self.assertLessEqual(stress["p10_reach"], stress["mean_reach"] + 1e-9)

    def test_core_cycle_and_gates(self):
        core = RedTeamCore()
        entry = core.run_cycle(seed=5)
        self.assertGreater(entry["after"]["detection"],
                           entry["before"]["detection"])
        self.assertFalse(AUTO_SEND)
        self.assertFalse(AUTO_DEPLOY)
        self.assertEqual(len(entry["journal_hash"]), 64)

    def test_benchmark_positive(self):
        b = benchmark(seeds=10)
        self.assertGreater(b["detection_improvement"], 0)
        self.assertGreater(b["amplifier_vs_concentrated"], 0)
        self.assertIn("caveat", b)


if __name__ == "__main__":
    unittest.main()
