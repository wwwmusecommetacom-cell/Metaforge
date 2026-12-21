import json, sys, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import genai_ollama as go

class FakeOllama(BaseHTTPRequestHandler):
    def _json(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path == "/api/version":
            self._json({"version": "fake"})
        elif self.path == "/api/tags":
            self._json({"models": [{"name": "llama3.2"}]})
    def do_POST(self):
        req = json.loads(self.rfile.read(
            int(self.headers.get("Content-Length", 0))))
        self._json({"response": f"echo: {req['prompt']}", "done": True})
    def log_message(self, *a):
        pass

class TestGenaiOllama(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), FakeOllama)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,
                         daemon=True).start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
    def client(self):
        return go.Client(base_url=f"http://127.0.0.1:{self.port}")
    def test_generate_content_shape(self):
        resp = self.client().models.generate_content(
            model="llama3.2", contents="hello Doug")
        self.assertEqual(resp.text, "echo: hello Doug")
        self.assertEqual(len(resp.audit_hash), 64)
        self.assertIn(resp.conscience_verdict,
                      ("proceed", "proceed_with_review", "pause_and_ask"))
    def test_list_models(self):
        self.assertEqual(self.client().models.list(), ["llama3.2"])
    def test_unavailable_is_honest(self):
        dead = go.Client(base_url="http://127.0.0.1:9")
        self.assertFalse(dead.available())
        with self.assertRaises(go.OllamaUnavailable):
            dead.models.generate_content(model="x", contents="hi")
