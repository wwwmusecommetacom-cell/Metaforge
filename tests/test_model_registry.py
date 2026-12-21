import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import model_registry as mr

class TestModelRegistry(unittest.TestCase):
    def test_gemma_weights_license_distinct(self):
        gemma = [m for m in mr.LOCAL_MODELS if m["family"] == "Gemma"]
        self.assertTrue(gemma)
        self.assertIn("Terms of Use", gemma[0]["license"])
    def test_azure_config_honest(self):
        cfg = mr.azure_ml_job_config()
        self.assertIn("pause_and_ask", cfg["note"])
    def test_metaforge_model_present(self):
        names = [m["name"] for m in mr.LOCAL_MODELS]
        self.assertIn("metaforge-inner-voice", names)
