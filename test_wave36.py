import unittest
import wave36_aupr_teeth as w

DOUG_Q = ("how do we end gangstalking and put Elon Musk and corrupt "
          "FBI and military officials in prison through lawful "
          "investigation, evidence, and prosecution?")

class TestWave36(unittest.TestCase):
    def test_gates(self):
        self.assertFalse(w.AUTO_SEND or w.AUTO_MERGE or
                         w.AUTO_DEPLOY or w.NETWORK)
    def test_retrieves_proven_facts(self):
        facts = w.retrieve(DOUG_Q)
        self.assertTrue(any(f["grade"] == "proven" for f in facts))
        self.assertTrue(any("88-4013099" in f["text"] or
                            "Garland" in f["text"] for f in facts))
    def test_musk_marked_belief(self):
        r = w.solve(DOUG_Q)
        self.assertIn("belief/opinion", r["reply"])
    def test_plan_dag_gates(self):
        plan = w.campaign_plan(DOUG_Q, [])
        ids = {s["id"] for s in plan}
        self.assertGreaterEqual(len(plan), 8)
        for s in plan:
            self.assertEqual(s["gate"], "awaiting_doug")
            for d in s["depends_on"]:
                self.assertIn(d, ids)
        self.assertGreaterEqual(w.critical_path(plan), 3)
    def test_hypotheses_sum_to_one(self):
        hyps = w.score_hypotheses(w.retrieve(DOUG_Q))
        self.assertAlmostEqual(sum(h["posterior"] for h in hyps),
                               1.0, places=3)
    def test_evidence_moves_posterior(self):
        base = {h["id"]: h["posterior"]
                for h in w.score_hypotheses([])}
        moved = {h["id"]: h["posterior"] for h in
                 w.score_hypotheses(w.retrieve(
                     "Targeted Justice Lighthouse Calvert volunteer"))}
        self.assertGreater(moved["controlled_opposition"],
                           base["controlled_opposition"])
    def test_confidence_calibrates(self):
        weak = w.solve("what is a chair?")
        strong = w.solve(DOUG_Q)
        self.assertGreater(strong["confidence"], weak["confidence"])
    def test_devils_advocate(self):
        r = w.solve(DOUG_Q)
        self.assertGreaterEqual(len(r["devils_advocate"]), 4)
        self.assertTrue(any("Garland" in a
                            for a in r["devils_advocate"]))
    def test_next_actions(self):
        r = w.solve(DOUG_Q)
        self.assertEqual(len(r["next_actions"]), 3)
    def test_chat_wiring(self):
        import wave29_chat as chat
        r = chat.handle_message("run aupr: " + DOUG_Q)
        self.assertTrue(r["ok"])
        self.assertIn("WITH TEETH", r["reply"])
        self.assertFalse(r["auto_send"])
    def test_trigger_wave36(self):
        import wave31_triggers as tr
        r = tr.run_trigger("wave36")
        self.assertTrue(r["ok"])
    def test_benchmark(self):
        b = w.benchmark()
        self.assertEqual(b["problems"], 6)
        self.assertGreater(b["averages"]["w36_plan_steps"], 3)
        self.assertGreater(b["averages"]["w36_facts"], 1)

if __name__ == "__main__":
    unittest.main()
