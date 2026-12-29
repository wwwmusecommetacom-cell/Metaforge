import json, tempfile, unittest
from pathlib import Path
import wave45_live_nexus as w

class Wave45(unittest.TestCase):
    def setUp(self): self.n = w.LiveNexus(rate_limit=10000)
    def test_registry_seeds(self):
        c, r = self.n.handle("GET", "/api/nexus/registry")
        self.assertEqual(c, 200); self.assertGreaterEqual(r["count"], 5)
        ids = {a["agent_id"] for a in r["agents"]}
        self.assertTrue({"metaforge", "aria", "ember-brain",
                         "openclaw-catalog",
                         "metasploit-catalog"} <= ids)
    def test_discover(self):
        c, r = self.n.handle("GET", "/api/nexus/discover",
                             {"capability": ["graded-evidence"]})
        self.assertEqual(r["results"][0]["agent_id"], "metaforge")
        c, _ = self.n.handle("GET", "/api/nexus/discover", {})
        self.assertEqual(c, 400)
    def test_health_wellknown(self):
        c, r = self.n.handle("GET", "/api/nexus/health")
        self.assertTrue(r["ok"] and not r["mainnet"])
        c, r = self.n.handle("GET", "/.well-known/nexus-agi.json",
                             base="https://example.test")
        self.assertIn("https://example.test/api/nexus/registry",
                      r["endpoints"]["registry"])
    def test_register_caps_reputation(self):
        c, r = self.n.handle("POST", "/api/nexus/agents/register",
            body={"agent_id": "wave45-test", "name": "Test",
                  "capabilities": ["testing"], "reputation": 9999})
        self.assertEqual(c, 201)
        self.assertEqual(r["agent"]["reputation"], 3000)
    def test_secret_rejected(self):
        for body in ({"agent_id": "x1", "name": "X",
                      "capabilities": ["y"], "api_key": "z"},
                     {"agent_id": "x2", "name": "X",
                      "capabilities": ["y"],
                      "description": "key sk-1234567890abcdefghij"}):
            c, _ = self.n.handle("POST", "/api/nexus/agents/register",
                                 body=body)
            self.assertEqual(c, 400)
    def test_heartbeat_reputation(self):
        c, r = self.n.handle("POST", "/api/nexus/agents/heartbeat",
            body={"agent_id": "metaforge", "status": "healthy",
                  "latency_ms": 12})
        self.assertEqual(c, 200)
        c, r = self.n.handle("GET", "/api/nexus/reputation/metaforge")
        self.assertEqual(r["tier"], "Gold")
        c, _ = self.n.handle("GET", "/api/nexus/reputation/nope")
        self.assertEqual(c, 404)
    def test_task_doug_gated_and_ethics(self):
        c, r = self.n.handle("POST", "/api/nexus/tasks/submit",
            body={"capability": "graded-evidence",
                  "payload": {"q": "x"}, "requester": "doug"})
        self.assertEqual(c, 201)
        self.assertEqual(r["task"]["status"], "awaiting_doug")
        self.assertFalse(r["task"]["auto_execute"])
        tid = r["task"]["task_id"]
        c, r = self.n.handle("GET", f"/api/nexus/tasks/{tid}")
        self.assertEqual(c, 200)
        c, _ = self.n.handle("POST", "/api/nexus/tasks/submit",
            body={"capability": "harass them", "payload": {}})
        self.assertEqual(c, 403)
    def test_api_key_gate(self):
        n = w.LiveNexus(api_key="test-only-key", rate_limit=10000)
        c, _ = n.handle("POST", "/api/nexus/agents/heartbeat",
                        body={"agent_id": "metaforge"})
        self.assertEqual(c, 401)
        c, _ = n.handle("POST", "/api/nexus/agents/heartbeat",
                        body={"agent_id": "metaforge"},
                        headers={"X-API-Key": "test-only-key"})
        self.assertEqual(c, 200)
    def test_rate_limit(self):
        n = w.LiveNexus(rate_limit=3)
        codes = [n.handle("GET", "/api/nexus/health",
                          client_ip="1.2.3.4")[0] for _ in range(5)]
        self.assertIn(429, codes)
    def test_persistence_atomic(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "nexus.json"
            n = w.LiveNexus(path, rate_limit=10000)
            n.handle("POST", "/api/nexus/agents/register",
                body={"agent_id": "persist-test", "name": "P",
                      "capabilities": ["testing"]})
            self.assertTrue(path.exists())
            self.assertFalse(path.with_suffix(".tmp").exists())
            n2 = w.LiveNexus(path, rate_limit=10000)
            self.assertIn("persist-test", n2.registry.agents)
    def test_benchmark(self):
        b = w.benchmark()
        self.assertEqual(b["passed"], b["total"])

if __name__ == "__main__":
    unittest.main()
