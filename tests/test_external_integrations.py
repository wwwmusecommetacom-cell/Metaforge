import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import external_integrations as ext
import openai_bridge as bridge

class TestExternal(unittest.TestCase):
    def test_chat_ui_env_points_at_bridge(self):
        self.assertIn("127.0.0.1:8765/v1", ext.chat_ui_env())
        self.assertIn("metaforge-inner-voice", ext.chat_ui_env())
    def test_mcp_configs_no_secrets(self):
        cfg = str(ext.mcp_configs())
        for name in ("huggingface", "colab-mcp", "google-analytics-mcp"):
            self.assertIn(name, cfg)
        self.assertIn("${HF_TOKEN}", cfg)
    def test_edge_tpu_honest(self):
        status = ext.edge_tpu_status()
        self.assertIn("available", status)
        if not status["devices"]:
            self.assertFalse(status["available"])
    def test_bridge_deliberates(self):
        reply = bridge.reply_text("email an untested solution to researchers")
        self.assertIn("pause_and_ask", reply)
        self.assertIn("no claim", reply)
