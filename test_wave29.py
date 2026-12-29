import json, tempfile, threading, unittest, urllib.request
import wave29_chat as w

class TestWave29(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(w.parse_command("investigate: TJ")[0], "investigate")
        self.assertEqual(w.parse_command("enhance: memory")[0], "enhance")
        self.assertEqual(w.parse_command("self-enhance: x")[0], "enhance")
        self.assertEqual(w.parse_command("hello")[0], "chat")
    def test_help_status_local(self):
        self.assertIn("investigate", w.handle_message("help")["reply"])
        self.assertIn("Alive", w.handle_message("status", env={})["reply"])
    def test_investigate_queued_no_send(self):
        with tempfile.TemporaryDirectory() as d:
            r = w.handle_message("investigate: public records", state_dir=d)
            self.assertTrue(r["ok"]); self.assertFalse(r["queued"]["auto_send"])
    def test_enhance_doug_gate(self):
        with tempfile.TemporaryDirectory() as d:
            r = w.handle_message("enhance: better memory", state_dir=d)
            self.assertEqual(r["queued"]["status"], "awaiting_doug")
            self.assertFalse(r["queued"]["auto_merge"])
    def test_chat_no_key_honest(self):
        r = w.handle_message("hi Metaforge", env={})
        self.assertFalse(r["ok"]); self.assertEqual(r["ember_status"], "not_configured")
    def test_chat_injected_ember(self):
        def fake(url, payload, key):
            assert payload["messages"][0]["role"] == "system"
            return {"choices": [{"message": {"content": "Hi Doug"}}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5}}
        r = w.handle_message("hi", env={"MODEL_API_KEY": "k"}, transport=fake)
        self.assertTrue(r["ok"]); self.assertEqual(r["reply"], "Hi Doug")
    def test_access_loopback_vs_public(self):
        self.assertTrue(w.access_allowed("127.0.0.1", {}, env={}))
        self.assertFalse(w.access_allowed("1.2.3.4", {}, env={}))
        self.assertTrue(w.access_allowed(
            "1.2.3.4", {"X-Metaforge-Token": "t"},
            env={"METAFORGE_CHAT_TOKEN": "t"}))
    def test_gates(self):
        self.assertTrue(w.GOD_FIRST); self.assertTrue(w.MENTAL_PRIVACY)
        self.assertFalse(w.AUTO_SEND); self.assertFalse(w.AUTO_MERGE)
    def test_daemon_chat_routes(self):
        import daemon
        with tempfile.TemporaryDirectory() as d:
            srv = daemon.serve(0, d, evolve=False)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                html = urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/chat", timeout=5).read().decode()
                self.assertIn("Talk to Metaforge", html)
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/chat",
                    data=json.dumps({"message": "help"}).encode(),
                    headers={"Content-Type": "application/json"})
                out = json.loads(urllib.request.urlopen(req, timeout=5).read())
                self.assertTrue(out["ok"]); self.assertEqual(out["kind"], "help")
            finally:
                srv.shutdown()

if __name__ == "__main__":
    unittest.main()
