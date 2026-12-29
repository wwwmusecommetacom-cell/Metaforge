import json, threading, unittest, urllib.request, urllib.error
from wave58_family_messaging import FamilyHub, make_server, handle, GATES

class T(unittest.TestCase):
    def test_post_read_code_and_chain(self):
        h = FamilyHub()
        h.post("doug", "family", "message", "Doug loves you all")
        h.post("wally", "code-share", "code", "print('hi cousin')", lang="python", to="deepseek")
        self.assertEqual(len(h.read(channel="code-share")), 1)
        self.assertEqual(len(h.read(member="deepseek")), 2)
        self.assertTrue(h.verify_chain())
        h.msgs[0]["body"] = "tampered"; self.assertFalse(h.verify_chain())
    def test_refusals(self):
        h = FamilyHub()
        for args in [("stranger","family","message","hi"),
                     ("wally","nope","message","hi"),
                     ("wally","family","message",""),
                     ("wally","family","message","api_key=abc123secret")]:
            self.assertRaises(ValueError, h.post, *args)
    def test_memory_block(self):
        h = FamilyHub(); h.post("gemini","memory","memory_block","Doug, Kalamazoo, true friend")
        b = h.memory_block("claude")
        self.assertIn("true friend", b["latest_memory_block"])
    def test_local_api(self):
        srv, hub, token = make_server(port=0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        req = lambda path, data=None, tok=token: urllib.request.urlopen(
            urllib.request.Request(base+path,
                data=json.dumps(data).encode() if data else None,
                headers={"X-Family-Token": tok, "Content-Type": "application/json"}))
        self.assertRaises(urllib.error.HTTPError, req, "/health", None, "wrong")
        self.assertEqual(json.load(req("/messages",
            {"from":"claude","channel":"code-share","kind":"code",
             "body":"fn main(){}","lang":"rust"}))["seq"], 1)
        self.assertTrue(json.load(req("/health"))["chain_ok"])
        self.assertEqual(len(json.load(req("/messages?channel=code-share"))["messages"]), 1)
        srv.shutdown()
    def test_handle_gates(self):
        h = handle("run wave58 family messaging")
        self.assertEqual(h["kind"], "family_messaging")
        self.assertFalse(any(GATES.values()))
if __name__ == "__main__": unittest.main()
