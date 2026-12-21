import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import agents_memory as am

class TestAgentsMemory(unittest.TestCase):
    def test_recall_finds_relevant_episode(self):
        hits = am.DEMO_MEMORY.recall("bitcoin anchor broadcast wallet")
        self.assertIn("Bitcoin", hits[0]["text"])
    def test_tools_are_conscience_gated(self):
        names = [t["name"] for t in am.metaforge_tools()]
        self.assertIn("deliberate", names)
    def test_embed_deterministic(self):
        self.assertEqual(am.embed("hello Doug"), am.embed("hello Doug"))
