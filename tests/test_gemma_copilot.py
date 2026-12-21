import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import gemma_copilot as gc

class TestGemmaCopilot(unittest.TestCase):
    def test_honest_absence(self):
        # Point at a dead port via monkeypatched constant check:
        # ask_gemma must report unavailable, never fake text.
        import unittest.mock as mock
        with mock.patch.object(gc, "OLLAMA", "http://127.0.0.1:9"):
            result = gc.ask_gemma("hello")
        self.assertFalse(result["available"])
        self.assertNotIn("text", result)
