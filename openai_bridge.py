"""OpenAI-compatible bridge so huggingface/chat-ui can talk to MetaForge.

chat-ui only speaks OpenAI-compatible APIs (OPENAI_BASE_URL + /models).
MetaForge is not an LLM, so this bridge honestly exposes what it *is*:
a deliberating system. A chat message is treated as a proposed action;
the reply is the InnerVoice deliberation + self-model introspection.
No claim of consciousness or general intelligence. Stdlib only.
Run:  PYTHONPATH=~/workspace/metaforge python3 openai_bridge.py [port]
Then in chat-ui .env.local: OPENAI_BASE_URL=http://127.0.0.1:8765/v1
"""
import json, sys, time, uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from inner_voice import InnerVoice          # noqa: E402
from self_model import SelfModel            # noqa: E402

VOICE = InnerVoice(SelfModel())
MODEL = "metaforge-inner-voice"

def reply_text(user_msg: str) -> str:
    d = VOICE.deliberate(user_msg.strip() or "say hello")
    s = VOICE.self_model.introspect()
    return (f"{VOICE.explain(d)}\n\n"
            f"Inner threads — goals: {d.threads['goals']} "
            f"Conscience: {d.threads['conscience']}\n\n"
            f"I am {s['identity']}. My goal is to {s['goal']}. "
            f"Uncertainty about my own consciousness: "
            f"{s['uncertainty_about_own_consciousness']} — I make no claim "
            f"either way. A human still decides.")

class H(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            self._json({"object": "list", "data": [
                {"id": MODEL, "object": "model", "created": int(time.time()),
                 "owned_by": "metaforge"}]})
        else:
            self._json({"error": "not found"}, 404)
    def do_POST(self):
        if not self.path.rstrip("/").endswith("/chat/completions"):
            return self._json({"error": "not found"}, 404)
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        msgs = [m.get("content", "") for m in req.get("messages", [])
                if m.get("role") == "user" and isinstance(m.get("content"), str)]
        text = reply_text(msgs[-1] if msgs else "")
        if req.get("stream"):
            cid = "chatcmpl-" + uuid.uuid4().hex[:12]
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream"); self.end_headers()
            for delta, finish in [({"role": "assistant", "content": text}, None),
                                  ({}, "stop")]:
                chunk = {"id": cid, "object": "chat.completion.chunk",
                         "created": int(time.time()), "model": MODEL,
                         "choices": [{"index": 0, "delta": delta,
                                      "finish_reason": finish}]}
                self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n"); return
        self._json({"id": "chatcmpl-" + uuid.uuid4().hex[:12],
                    "object": "chat.completion", "created": int(time.time()),
                    "model": MODEL,
                    "choices": [{"index": 0, "finish_reason": "stop",
                                 "message": {"role": "assistant", "content": text}}],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0,
                              "total_tokens": 0}})
    def log_message(self, *a): pass

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"MetaForge bridge on http://127.0.0.1:{port}/v1  (model: {MODEL})")
    HTTPServer(("127.0.0.1", port), H).serve_forever()
