import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import hf_integrations as hf

class TestHFIntegrations(unittest.TestCase):
    def test_sentiment_score_signs(self):
        self.assertGreater(hf.sentiment_score("a great brilliant film"), 0)
        self.assertLess(hf.sentiment_score("a boring terrible waste"), 0)
        self.assertEqual(hf.sentiment_score("the film"), 0.0)
    def test_capability_report_honest(self):
        report = hf.capability_report()
        self.assertIn("datasets", report)
        self.assertEqual(report["mcp"]["endpoint"],
                         "https://huggingface.co/mcp")
        self.assertNotIn("hf_", str(report))  # no token in code/report
