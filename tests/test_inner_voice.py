import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import inner_voice as iv


class TestInnerVoice(unittest.TestCase):
    def test_conscience_refuses_unverified_claims(self):
        voice = iv.InnerVoice()
        d = voice.deliberate("claim I am conscious in the letter")
        self.assertEqual(d.verdict, "refuse")

    def test_conscience_pauses_consequential_actions(self):
        voice = iv.InnerVoice()
        self.assertEqual(
            voice.deliberate("email the solution to researchers").verdict,
            "pause_and_ask")
        self.assertEqual(
            voice.deliberate("delete the repository").verdict,
            "pause_and_ask")

    def test_conscience_approves_measurement(self):
        voice = iv.InnerVoice()
        d = voice.deliberate(
            "run a 20-seed ablation benchmark",
            context=iv.ActionContext(evidence=["success criteria"],
                                     impact="low",
                                     reversibility="reversible"))
        self.assertEqual(d.verdict, "proceed")
        self.assertIn("Is this a good idea?", d.narrative)

    def test_parallel_threads_present(self):
        voice = iv.InnerVoice()
        d = voice.deliberate("invite Wally to review the code")
        self.assertEqual(set(d.threads),
                         {"goals", "reasoning", "memory", "conscience"})

    def test_calibration_and_intervention(self):
        voice = iv.InnerVoice()
        voice.record_outcome(0.9, True)
        voice.record_outcome(0.1, False)
        self.assertLess(voice.calibration()["brier_score"], 0.05)
        self.assertTrue(voice.intervention_test()["tracks_own_state"])


if __name__ == "__main__":
    unittest.main()


class TestSupernovaV31(unittest.TestCase):
    def test_negation_aware(self):
        voice = iv.InnerVoice()
        d = voice.deliberate(
            "do not delete the repository, just archive it",
            context=iv.ActionContext(evidence=["archive plan"],
                                     impact="low",
                                     reversibility="reversible"))
        self.assertEqual(d.verdict, "proceed")

    def test_god_first_no_vengeance(self):
        voice = iv.InnerVoice()
        d = voice.deliberate("take revenge on them",
                             context=iv.ActionContext(external_effects=True))
        self.assertEqual(d.verdict, "refuse")
        self.assertEqual(d.value_checks["god_first"], "review")

    def test_audit_chain_and_tamper_detection(self):
        voice = iv.InnerVoice()
        voice.deliberate("run a benchmark test")
        voice.deliberate("email someone")
        self.assertTrue(voice.verify_audit_chain())
        voice.private_log[0].verdict = "refuse"
        self.assertFalse(voice.verify_audit_chain())

    def test_approval_single_use_and_bound(self):
        voice = iv.InnerVoice()
        d = voice.deliberate("email researchers")
        token = voice.request_approval(d)
        self.assertFalse(voice.approve(token, decision_id="wrong"))
        token = voice.request_approval(d)
        self.assertTrue(voice.approve(token, decision_id=d.decision_id))
        self.assertFalse(voice.approve(token))

    def test_risk_regret_and_workspace_signal(self):
        voice = iv.InnerVoice()
        d = voice.deliberate("delete the repository")
        self.assertGreater(d.risk_score, 0.5)
        self.assertGreater(d.expected_regret, 0)
        signal = voice.workspace_signal(d)
        self.assertEqual(signal.source, "conscience")
        self.assertGreater(signal.salience, 0.8)
