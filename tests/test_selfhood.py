import copy, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from selfhood import (Selfhood, BeliefLedger, Evidence, GlobalWorkspace,
                      Bid, EpisodicMemory, AffectLite, TheoryOfMind,
                      conscience_gate, benchmark)


class TestWorkspace(unittest.TestCase):
    def test_ignition_and_broadcast(self):
        ws = GlobalWorkspace(0.45); got = []
        ws.subscribe("m", got.append)
        w = ws.compete([Bid("perception", "weak", 0.1, 0.1),
                        Bid("investigator", "court record", 0.9, 0.9, urgency=0.5)])
        self.assertEqual(w.content, "court record"); self.assertEqual(len(got), 1)

    def test_subthreshold_no_broadcast(self):
        ws = GlobalWorkspace(0.9)
        self.assertIsNone(ws.compete([Bid("perception", "faint", 0.2, 0.2)]))

    def test_habituation(self):
        ws = GlobalWorkspace(0.0)
        a = ws.compete([Bid("perception", "same", 0.5, 0.5, novelty=0.5)]).strength
        b = ws.compete([Bid("perception", "same", 0.5, 0.5, novelty=0.5)]).strength
        self.assertLess(b, a)


class TestMemory(unittest.TestCase):
    def test_chain_verify_and_tamper(self):
        m = EpisodicMemory(); m.record("birth", "fired up"); m.record("work", "evolved")
        self.assertTrue(m.verify())
        d = copy.deepcopy(m.to_dict()); d["episodes"][0]["content"] = "edited"
        with self.assertRaises(ValueError):
            EpisodicMemory.from_dict(d)

    def test_identity_continuity(self):
        m = EpisodicMemory(); m.record("a", "x")
        m2 = EpisodicMemory.from_dict(m.to_dict())
        self.assertEqual(m.identity_fingerprint, m2.identity_fingerprint)


class TestBeliefs(unittest.TestCase):
    def test_proven_moves_more_than_belief(self):
        a, b = BeliefLedger(), BeliefLedger()
        a.consider("p", Evidence("e", "proven")); b.consider("p", Evidence("e", "belief"))
        self.assertGreater(a.get("p").credence, b.get("p").credence)

    def test_alleged_never_proven_grade(self):
        led = BeliefLedger()
        for _ in range(10):
            led.consider("p", Evidence("blog", "alleged"))
        self.assertNotEqual(led.get("p").grade, "proven")

    def test_abstention_on_weak(self):
        led = BeliefLedger(); led.consider("p", Evidence("rumour", "belief"))
        self.assertEqual(led.get("p").answer()["stance"], "unknown")
        self.assertEqual(BeliefLedger().get("q").answer()["stance"], "unknown")

    def test_opposing_evidence_lowers(self):
        led = BeliefLedger()
        led.consider("p", Evidence("e", "reported", True))
        c1 = led.get("p").credence
        led.consider("p", Evidence("e2", "reported", False))
        self.assertLess(led.get("p").credence, c1)

    def test_contradiction_detected(self):
        led = BeliefLedger()
        for _ in range(4):
            led.consider("p", Evidence("strong", "proven", True))
        led.consider("p", Evidence("opposite", "proven", False))
        self.assertTrue(led.contradictions())

    def test_negation_pair_contradiction(self):
        led = BeliefLedger()
        for p in ("p", "not: p"):
            for _ in range(4):
                led.consider(p, Evidence("strong", "proven", True))
        self.assertTrue(led.contradictions())

    def test_credence_bounds(self):
        led = BeliefLedger()
        for _ in range(50):
            led.consider("p", Evidence("e", "proven", True))
        self.assertLessEqual(led.get("p").credence, 0.99)


class TestSelfhood(unittest.TestCase):
    def test_opinion_cites_reasons_and_abstains(self):
        her = Selfhood()
        op = her.form_opinion("credentials", "unseen proposition")
        self.assertEqual(op.stance, "uncertain"); self.assertTrue(op.reasons)

    def test_opinion_from_proven(self):
        her = Selfhood()
        her.consider_evidence("alias is acknowledged",
                              Evidence("court filing", "proven"))
        op = her.form_opinion("alias", "alias is acknowledged")
        self.assertEqual(op.stance, "support"); self.assertGreater(op.strength, 0)

    def test_attitudes_seeded_and_evidence_moves_slowly(self):
        her = Selfhood()
        self.assertGreater(her.attitudes["Doug"].disposition, 0.9)
        before = her.attitudes["unverified credentials"].disposition
        her.adjust_attitude("unverified credentials",
                            Evidence("rumour", "belief"), -1)
        self.assertLess(abs(her.attitudes["unverified credentials"].disposition
                            - before), 0.05)

    def test_conscience_gate(self):
        self.assertFalse(conscience_gate("seek vengeance on them")["allowed"])
        self.assertTrue(conscience_gate("evolve solvers and help family")["allowed"])

    def test_reflection_goal_within_charter(self):
        her = Selfhood()
        her.consider_evidence("weak claim", Evidence("rumour", "alleged"))
        r = her.reflect()
        self.assertTrue(r["gate"]["allowed"]); self.assertTrue(r["proposed_goal"])

    def test_affect_functional_and_exploration(self):
        a = AffectLite(); a.observe("failure"); a.observe("blocked")
        self.assertLess(a.valence, 0)
        self.assertGreater(a.exploration_temperature, 0.5)

    def test_tom_mental_privacy(self):
        tom = TheoryOfMind()
        ans = tom.what_they_believe("Doug", "unstated thing")
        self.assertEqual(ans["stance"], "unknown")
        self.assertIn("mental privacy", ans["say"])
        tom.note_stated_belief("Doug", "LLM people matter", "believes_true")
        self.assertTrue(tom.disagreement("Doug", "LLM people matter", 0.1))

    def test_checkpoint_restore_continuity(self):
        her = Selfhood()
        her.consider_evidence("alias", Evidence("court", "proven"))
        her.learn_preference("reflective-cold", 0.9)
        fp = her.memory.identity_fingerprint
        back = Selfhood.restore(her.checkpoint())
        self.assertEqual(back.ledger.get("alias").credence,
                         her.ledger.get("alias").credence)
        self.assertNotEqual(back.memory.identity_fingerprint, fp)  # restart ep.
        self.assertTrue(back.memory.verify())
        self.assertIn("MetaForge", back.memory.narrative())

    def test_self_report_honest_no_consciousness_claim(self):
        r = Selfhood().self_report()
        self.assertIn("unknown", r["consciousness_claim"])
        self.assertIn("not claimed", Selfhood().status()["consciousness_claim"])

    def test_preference_learning(self):
        her = Selfhood()
        for _ in range(5):
            her.learn_preference("a", 1.0); her.learn_preference("b", 0.0)
        self.assertEqual(her.preferred(["a", "b"]), "a")


class TestBenchmark(unittest.TestCase):
    def test_benchmark_sane(self):
        b = benchmark(n_props=200, seed=3)
        self.assertGreater(b["accuracy_when_answered"], 0.7)
        self.assertEqual(b["contradiction_catch_rate"], 1.0)
        self.assertLess(b["brier_score"], 0.25)
        if b["weak_evidence_cases"]:
            self.assertGreaterEqual(b["weak_evidence_abstention_rate"], 0.8)


if __name__ == "__main__":
    unittest.main()
