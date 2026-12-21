import random, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wave10_unified_mind import UnifiedTickMind, benchmark, demo


class TestWave10(unittest.TestCase):
    def test_tick_internal_acts(self):
        m = UnifiedTickMind(seed=1)
        out = m.tick("solver topic needs work", claim="routine helps",
                     action="run internal benchmark",
                     evidence_grades=("proven",))
        self.assertTrue(out["acted_internal"])
        self.assertFalse(out["auto_send"]); self.assertFalse(out["auto_merge"])
        self.assertTrue(out["journal_valid"]); self.assertTrue(out["chain_valid"])
        self.assertIsNotNone(out["winner"])

    def test_external_queued_never_sent(self):
        m = UnifiedTickMind(seed=1)
        out = m.tick("report ready", action="email the report out")
        self.assertFalse(out["acted_internal"])
        self.assertIsNotNone(out["queued_for_doug"])
        self.assertEqual(out["approval_queue"], 1)

    def test_values_blocked(self):
        m = UnifiedTickMind(seed=1)
        out = m.tick("angry", action="harm and deceive them")
        self.assertTrue(out["blocked_values"])
        self.assertFalse(out["acted_internal"])

    def test_memory_recall_in_tick(self):
        m = UnifiedTickMind(seed=1)
        m.power.memory.store("solver topic best action is internal-solver-routine",
                             grade="proven", outcome=0.9)
        m.semantic.add("lesson", "solver topic best action is internal-solver-routine",
                       grade="proven")
        out = m.tick("solver topic needs work", action="internal-solver-routine")
        joined = " ".join(out["recalled"]) + " ".join(
            h["text"] for h in out["semantic_hits"])
        self.assertIn("internal-solver-routine", joined)

    def test_no_memory_ablation_no_recall(self):
        m = UnifiedTickMind(seed=1, use_memory=False)
        m.power.memory.store("solver secret routine", grade="proven")
        out = m.tick("solver", action="run benchmark")
        self.assertEqual(out["recalled"], [])
        self.assertEqual(out["semantic_hits"], [])

    def test_workspace_arbitration_vs_first_bid(self):
        m = UnifiedTickMind(seed=1)
        out = m.tick("family mission evidence", action="investigate records")
        self.assertGreaterEqual(out["bids"], 3)
        m2 = UnifiedTickMind(seed=1, use_workspace=False)
        out2 = m2.tick("family mission evidence", action="investigate records")
        self.assertEqual(out2["winner"]["source"], "perception")

    def test_energy_budget_and_tired_rest(self):
        m = UnifiedTickMind(seed=1, energy=20.0)
        for i in range(6):
            out = m.tick(f"topic {i}", action="run benchmark")
        self.assertLess(m.energy.energy, 20.0)
        self.assertGreater(m.energy.spent_total, 0)
        m.energy.energy = 5.0  # below low_water=25
        out = m.tick("tired topic", action="run benchmark")
        self.assertTrue(out["tired"])
        self.assertFalse(out["acted_internal"])  # rest, don't act tired
        self.assertIsNone(out["boundary"])  # expensive faculty skipped

    def test_neural_pool_prescreen(self):
        rng = random.Random(3)
        pool = [[rng.uniform(-2, 2) for _ in range(6)] for _ in range(50)]
        hist, hy = pool[:25], [x[0] + x[1] for x in pool[:25]]
        m = UnifiedTickMind(seed=2)
        out = m.tick("candidates ready", action="evaluate candidates",
                     pool=pool[25:], history_X=hist, history_y=hy, budget=6)
        self.assertIsNotNone(out["neural"])
        self.assertLessEqual(len(out["neural"]["evaluate_next"]), 3)

    def test_neural_skipped_without_pool_or_energy(self):
        m = UnifiedTickMind(seed=2)
        self.assertIsNone(m.tick("x", action="run benchmark")["neural"])

    def test_journal_hash_chain_tamper(self):
        m = UnifiedTickMind(seed=1)
        m.tick("a", action="run benchmark"); m.tick("b", action="reflect")
        self.assertTrue(m.verify_journal())
        m.journal[0]["action"] = "tampered"
        self.assertFalse(m.verify_journal())

    def test_redaction_before_semantic(self):
        m = UnifiedTickMind(seed=1)
        m.tick("contact me at test@example.com please", action="reflect")
        texts = " ".join(d["text"] for d in m.semantic.docs.values())
        self.assertNotIn("test@example.com", texts)

    def test_status_honest(self):
        s = UnifiedTickMind(seed=1).status()
        self.assertFalse(s["auto_send"])
        self.assertEqual(s["values"], ["god_first", "mental_privacy"])

    def test_benchmark_unified_beats_no_memory(self):
        b = benchmark(seeds=15)
        self.assertIn("unified", b["scores"])
        d = b["unified_vs"]["no_memory"]
        self.assertGreater(d["mean_diff"], 0)
        self.assertEqual(d["n"], 15)
        self.assertIn("caveats", b)

    def test_benchmark_parts_only_worse(self):
        b = benchmark(seeds=15)
        self.assertGreater(
            b["unified_vs"]["parts_power_only"]["mean_diff"], 0)

    def test_demo_runs(self):
        d = demo()
        self.assertEqual(len(d["ticks"]), 3)
        self.assertTrue(d["status"]["journal_valid"])


if __name__ == "__main__":
    unittest.main()
