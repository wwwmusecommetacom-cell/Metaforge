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
        d = voice.deliberate("run a 20-seed ablation benchmark")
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
