import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import anthropic_adapter as aa

class TestAnthropicAdapter(unittest.TestCase):
    def test_tool_schema_generation(self):
        def get_weather(location: str, days: int = 1) -> dict:
            """Get weather forecast."""
            return {}
        schema = aa.tool_schema(get_weather)
        self.assertEqual(schema["name"], "get_weather")
        self.assertEqual(schema["input_schema"]["required"], ["location"])
        self.assertEqual(
            schema["input_schema"]["properties"]["days"]["type"],
            "integer")
    def test_message_blocks(self):
        msg = aa.Message("hello", "llama3.2")
        self.assertEqual(msg.text, "hello")
        self.assertEqual(msg.content[0]["type"], "text")
    def test_token_estimate_labelled(self):
        client = aa.AnthropicClient()
        est = client.messages.count_tokens(
            [{"role": "user", "content": "hi"}])
        self.assertIn("estimate", est["note"])
