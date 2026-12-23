import unittest
import wave28_ember_openminion as w

class TestWave28(unittest.TestCase):
    def test_model_and_base(self):
        self.assertEqual(w.MODEL, "muse-ember-1.1")
        self.assertEqual(w.BASE_URL, "https://api.meta.ai/v1")
    def test_no_key_honest(self):
        r = w.call_ember([{"role": "user", "content": "hi"}], env={})
        self.assertFalse(r["ok"]); self.assertEqual(r["status"], "not_configured")
    def test_status_never_exposes_key(self):
        s = w.status(env={"MODEL_API_KEY": "SECRETVALUE"})
        self.assertTrue(s["key_present"])
        self.assertNotIn("SECRETVALUE", str(s))
    def test_gates(self):
        self.assertFalse(w.AUTO_SEND); self.assertTrue(w.GOD_FIRST)
        self.assertTrue(w.MENTAL_PRIVACY)
    def test_routing(self):
        self.assertEqual(w.route("route")["reasoning_effort"], "low")
        self.assertEqual(w.route("research")["reasoning_effort"], "high")
    def test_chat_request_tools_schema_stream(self):
        req = w.build_chat_request(
            [{"role": "user", "content": "x"}], tools=[{"type": "function"}],
            json_schema={"type": "object"}, stream=True)
        p = req["payload"]
        self.assertEqual(p["tool_choice"], "auto"); self.assertTrue(p["stream"])
        self.assertEqual(p["response_format"]["type"], "json_schema")
    def test_multimodal_parts(self):
        req = w.build_chat_request([{"role": "user", "content": "see"}],
                                   image_urls=["https://example.com/a.png"])
        parts = req["payload"]["messages"][-1]["content"]
        self.assertEqual(parts[1]["type"], "image_url")
    def test_responses_request(self):
        req = w.build_responses_request("deep question")
        self.assertTrue(req["url"].endswith("/responses"))
        self.assertIn("reasoning", req["payload"])
    def test_write_tool_gated_read_free(self):
        self.assertFalse(w.tool_spec("read", "d", {})["approval_required"])
        self.assertTrue(w.tool_spec("send", "d", {}, scope="WRITE")
                        ["approval_required"])
    def test_subagent_isolated(self):
        s = w.subagent_spec("helper", "do bounded work")
        self.assertTrue(s["isolated_context"]); self.assertFalse(s["auto_send"])
    def test_spend_guard(self):
        g = w.SpendGuard(daily_cap_usd=0.01)
        self.assertFalse(g.check(1_000_000, 1_000_000)["ok"])
        with self.assertRaises(RuntimeError):
            g.record(1_000_000, 1_000_000)
    def test_live_call_injected_transport(self):
        seen = {}
        def fake(url, payload, key):
            seen["url"] = url; seen["model"] = payload["model"]
            return {"choices": [{"message": {"content": "ok"}}],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 50}}
        r = w.call_ember([{"role": "user", "content": "hi"}],
                         env={"MODEL_API_KEY": "k"}, transport=fake)
        self.assertTrue(r["ok"]); self.assertEqual(seen["model"], w.MODEL)
        self.assertNotIn("k", str({k2: v for k2, v in r.items()
                                   if k2 != "data"}).replace("ok", ""))
    def test_openminion_config_env_only(self):
        c = w.openminion_config()
        self.assertEqual(c["api_key_env"], "MODEL_API_KEY")
        self.assertNotIn("api_key", [k for k in c if k != "api_key_env"])
    def test_benchmark_honest(self):
        b = w.benchmark()
        self.assertTrue(b["synthetic"]); self.assertTrue(b["spend_guard_blocks_over_cap"])
        self.assertGreater(b["routing_match"], b["always_medium_baseline"])

if __name__ == "__main__":
    unittest.main()
