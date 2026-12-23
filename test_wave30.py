import json, tempfile, unittest
import wave30_screenshot_context as shot
import wave29_chat as chat

class T(unittest.TestCase):
    def test_context_opinion_marked(self):
        c = shot.system_context()
        self.assertIn("discussions/45", c)
        self.assertIn("Opinion (Doug's personal opinion, "
                      "not verified fact)", c)
        self.assertIn("mailbox full", c)
        self.assertIn("88-4013099", c)
    def test_system_carries_context(self):
        self.assertIn("Targeted Justice signup", chat.SYSTEM)
    def test_screenshot_command_queues_once(self):
        with tempfile.TemporaryDirectory() as d:
            r = chat.handle_message("screenshot", state_dir=d)
            self.assertTrue(r["ok"]); self.assertIsNotNone(r["queued"])
            self.assertFalse(r["queued"]["auto_send"])
            r2 = chat.handle_message("screenshot", state_dir=d)
            self.assertIsNone(r2["queued"])  # idempotent
            items = json.loads(open(d+"/chat_queue.json").read())
            self.assertEqual(len(items), 1)
            self.assertTrue(items[0]["plan"])
    def test_ember_sees_image(self):
        seen = {}
        def transport(url, payload, key):
            seen.update(payload)
            return {"choices":[{"message":{"content":"I see it Doug"}}],
                    "usage":{"prompt_tokens":10,"completion_tokens":5}}
        r = chat.handle_message(
            "what does the screenshot show?", transport=transport,
            env={"MODEL_API_KEY":"test-only"})
        self.assertTrue(r["ok"])
        parts = seen["messages"][-1]["content"]
        self.assertTrue(any(p.get("type")=="image_url" and
                            "user-attachments" in p["image_url"]["url"]
                            for p in parts))
    def test_gates(self):
        i = shot.investigate_item()
        self.assertFalse(i["auto_send"]); self.assertTrue(i["god_first"])
        self.assertTrue(i["opinion_marked"])

if __name__ == "__main__":
    unittest.main()
