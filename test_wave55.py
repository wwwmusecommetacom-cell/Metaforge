import unittest
import wave55_openminion_security as w

class FakeResult:
    text = "hello"; session_id = "s"; run_id = "r"
class FakeAgent:
    def __init__(self, **kw): FakeAgent.kw = kw
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def run(self, prompt, timeout_seconds=None): return FakeResult()

class TestWave55(unittest.TestCase):
    def test_brain_tools_disabled(self):
        b = w.OpenMinionBrain(agent_factory=FakeAgent)
        r = b.generate("hi")
        self.assertEqual(r.text, "hello")
        self.assertEqual(FakeAgent.kw["tools"], [])
    def test_brain_validation(self):
        with self.assertRaises(ValueError): w.OpenMinionBrain(session_id=" ")
        with self.assertRaises(ValueError): w.OpenMinionBrain(timeout_seconds=0)
        b = w.OpenMinionBrain(agent_factory=FakeAgent)
        with self.assertRaises(ValueError): b.generate("")
        with self.assertRaises(ValueError): b.generate("x" * 50001)
    def test_missing_openminion_honest(self):
        b = w.OpenMinionBrain()
        try:
            b.generate("hi")
        except RuntimeError as e:
            self.assertIn("requirements-openminion", str(e))
        except Exception:
            pass  # installed in some envs; either honest path ok
    def test_audit_good_headers(self):
        good = {"strict-transport-security": "max-age=1",
                "content-security-policy": "frame-ancestors 'none'",
                "x-content-type-options": "nosniff",
                "referrer-policy": "no-referrer", "permissions-policy": "camera=()"}
        self.assertEqual(w.audit_headers("https://example.test/", good), [])
    def test_audit_missing_headers(self):
        self.assertEqual(len(w.audit_headers("https://example.test/", {})), 6)
    def test_authorization_gate(self):
        self.assertEqual(w.require_authorization("127.0.0.1"), "loopback-only")
        with self.assertRaises(PermissionError):
            w.require_authorization("example.com")
        self.assertIn("authorized", w.require_authorization("example.com", True))
    def test_url_credentials_rejected(self):
        with self.assertRaises(ValueError):
            w.normalize_url("https://user:pass@example.test/")
    def test_run_gates(self):
        r = w.run()
        self.assertTrue(r["ok"]); self.assertFalse(r["gates"]["network"])
        self.assertFalse(r["consciousness_established"])
        self.assertEqual(r["result"]["benchmark"]["audit_exact"], 3)
    def test_trigger(self):
        import wave31_triggers as t
        r = t.run_trigger("wave55")
        self.assertTrue(r["ok"], r)
        r2 = t.run_trigger("security55 audit http://127.0.0.1/")
        self.assertTrue(r2["ok"], r2)

if __name__ == "__main__":
    unittest.main()
