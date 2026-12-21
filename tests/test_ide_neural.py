import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import ide_neural as ind

class TestIdeNeural(unittest.TestCase):
    def test_continue_config_wires_metaforge(self):
        self.assertIn("metaforge-inner-voice", ind.CONTINUE_CONFIG)
        self.assertIn("127.0.0.1:11434", ind.CONTINUE_CONFIG)
        self.assertIn("No claim of consciousness", ind.CONTINUE_CONFIG)
    def test_recurrent_cell_state_evolves(self):
        cell = ind.RecurrentCell()
        h1 = cell.step([1.0, 0.0, 0.0, 0.0])
        h2 = cell.step([1.0, 0.0, 0.0, 0.0])
        self.assertNotEqual(h1, h2)  # recurrence: same input, new state
        self.assertTrue(all(-1 < v < 1 for v in h2))
