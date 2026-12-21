import re, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import copilot_plugin as cp

class TestCopilotPlugin(unittest.TestCase):
    def test_generate_and_validate(self):
        report = cp.generate()
        self.assertTrue(report["valid"])
        self.assertEqual(len(report["skills"]), 6)
    def test_no_secrets_in_plugin(self):
        text = "".join(p.read_text() for p in cp.PLUGIN.rglob("*")
                       if p.is_file())
        self.assertIsNone(re.search(r"hf_[A-Za-z0-9]{20,}", text))
