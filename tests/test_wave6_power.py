import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from wave6_power import (EpisodicMemory, CausalWorldModel,
                         HierarchicalPlanner, Action, DebateVerifier,
                         MDLSynthesiser, FrontierCurriculum, PowerCore,
                         benchmark)


class TestMemory(unittest.TestCase):
    def test_chain_valid_and_tamper_detected(self):
        m = EpisodicMemory()
        m.store("a", outcome=1); m.store("b", outcome=1)
        self.assertTrue(m.verify_chain())
        m.episodes[0].text = "tampered"
        self.assertFalse(m.verify_chain())

    def test_consolidation_gate_requires_k(self):
        m = EpisodicMemory(gate_k=3)
        e = [m.store(f"fact {i}", outcome=1) for i in range(2)]
        self.assertIsNone(m.consolidate("lesson", [x.hash for x in e]))

    def test_consolidation_keeps_raw_and_provenance(self):
        m = EpisodicMemory()
        e = [m.store(f"fact {i}", grade="proven", outcome=1)
             for i in range(4)]
        lesson = m.consolidate("lesson", [x.hash for x in e])
        self.assertIsNotNone(lesson)
        self.assertEqual(len(m.episodes), 4)          # raw preserved
        self.assertEqual(len(lesson.support), 4)
        self.assertGreater(lesson.confidence, 0.5)

    def test_contradictory_episodes_not_consolidated(self):
        m = EpisodicMemory()
        e = [m.store("x", outcome=o) for o in (1, -1, 1, -1)]
        self.assertIsNone(m.consolidate("bad", [x.hash for x in e]))

    def test_recall_ranks_proven_over_alleged(self):
        m = EpisodicMemory()
        m.store("railway status down", grade="alleged")
        m.store("railway status ok", grade="proven")
        hits = m.recall("railway status", k=1)
        self.assertIn("ok", hits[0].text)

    def test_replay_prioritises_surprise(self):
        m = EpisodicMemory()
        m.store("boring", surprise=0.0, outcome=0)
        m.store("shocking failure", surprise=1.0, outcome=-1)
        self.assertEqual(m.replay_batch(1)[0].text, "shocking failure")


class TestCausal(unittest.TestCase):
    def _confounded(self):
        import random
        rng = random.Random(1)
        wm = CausalWorldModel({"Z": (), "X": ("Z",), "Y": ("Z", "X")})
        for _ in range(800):
            z = int(rng.random() < 0.5)
            x = int(rng.random() < (0.9 if z else 0.1))
            y = int(rng.random() < (0.9 if z else 0.1))
            wm.observe({"Z": z, "X": x, "Y": y})
        return wm

    def test_do_differs_from_observe_under_confounding(self):
        wm = self._confounded()
        self.assertLess(abs(wm.causal_effect("X", "Y")), 0.2)
        self.assertGreater(wm.correlational_effect("X", "Y"), 0.3)

    def test_best_experiment_returns_candidate(self):
        wm = self._confounded()
        self.assertIn(wm.best_experiment(["X", "Z"], "Y"), ("X", "Z"))


class TestPlanner(unittest.TestCase):
    def _planner(self):
        return HierarchicalPlanner([
            Action("gather", frozenset(), frozenset({"data"}), cost=2),
            Action("verify", frozenset({"data"}), frozenset({"checked"})),
            Action("draft", frozenset({"checked"}), frozenset({"draft"})),
            Action("publish", frozenset({"draft"}), frozenset({"done"}),
                   external=True)])

    def test_hierarchical_plan_and_external_gate(self):
        p = self._planner().plan(set(), [{"checked"}, {"done"}])
        self.assertTrue(p["ok"])
        self.assertEqual(p["plan"],
                         ["gather", "verify", "draft", "publish"])
        self.assertEqual(p["external_gated"], ["publish"])
        self.assertFalse(p["auto_send"])

    def test_replan_around_failure(self):
        planner = HierarchicalPlanner([
            Action("a", frozenset(), frozenset({"x"})),
            Action("b", frozenset(), frozenset({"x"}), cost=3),
            Action("c", frozenset({"x"}), frozenset({"y"}))])
        p = planner.replan(set(), [{"y"}], failed_action="a")
        self.assertTrue(p["ok"]); self.assertIn("b", p["plan"])

    def test_impossible_goal_reported(self):
        p = self._planner().plan(set(), [{"nonexistent"}])
        self.assertFalse(p["ok"])


class TestDebate(unittest.TestCase):
    def test_values_veto_blocks(self):
        v = DebateVerifier().verify("plan vengeance", ("proven",))
        self.assertEqual(v["verdict"], "blocked_values")

    def test_external_action_gated_to_doug(self):
        v = DebateVerifier().verify("claim reported", ("reported",),
                                    action="send email")
        self.assertTrue(v["external_gated"])
        self.assertEqual(v["approval_required"], "Doug")
        self.assertFalse(v["auto_send"])

    def test_strong_evidence_supported(self):
        v = DebateVerifier().verify("maybe reported claim",
                                    ("proven", "proven"))
        self.assertIn(v["verdict"], ("supported", "abstain_disagreement"))

    def test_critic_weight_falls_with_bad_track_record(self):
        v = DebateVerifier()
        c = v.critics[0]
        before = c.weight
        for _ in range(10):
            c.record(0.99, 0)
        self.assertLess(c.weight, before)


class TestMDL(unittest.TestCase):
    def test_simple_law_prefers_simple_program(self):
        xs = [i / 5 for i in range(-15, 16)]
        ys = [2 * x for x in xs]
        m = MDLSynthesiser().fit(xs, ys)
        self.assertLessEqual(m["size"], 3)
        self.assertLess(MDLSynthesiser.evaluate(m, xs, ys), 0.01)


class TestCurriculum(unittest.TestCase):
    def test_frontier_task_near_target(self):
        c = FrontierCurriculum()
        t = c.next_task()
        self.assertGreater(t["p_success"], 0.35)
        self.assertLess(t["p_success"], 0.9)

    def test_rating_moves_with_outcome(self):
        c = FrontierCurriculum()
        r0 = c.rating["memory"]
        c.record("memory", 0.5, True)
        self.assertGreater(c.rating["memory"], r0)


class TestPowerCore(unittest.TestCase):
    def test_tick_gates_external_and_never_auto_sends(self):
        core = PowerCore()
        r = core.tick("obs", claim="reported claim", action="publish post")
        self.assertFalse(r["auto_send"])
        self.assertEqual(r["approval_queue"], 1)

    def test_benchmark_shape(self):
        b = benchmark(seeds=3)
        self.assertEqual(b["seeds"], 3)
        for res in b["results"].values():
            self.assertEqual(len(res["ci95"]), 2)
            self.assertEqual(res["n_seeds"], 3)


if __name__ == "__main__":
    unittest.main()
