import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from wave7_unified import UnifiedMind

class TestUnifiedMind(unittest.TestCase):
    def test_refusal_and_queue(self):
        mind = UnifiedMind()
        r = mind.tick("claim time", "claim I am conscious")
        self.assertEqual(r["conscience_verdict"], "refuse")
        self.assertFalse(r["acted"])
        r = mind.tick("help", "email an untested solution")
        self.assertTrue(r["queued_for_doug"])
        self.assertTrue(mind.memory.verify_chain())
