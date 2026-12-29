import unittest, wave48_cookbook as w
class T(unittest.TestCase):
 def test_index(self):
  self.assertEqual(len(w.INDEX),10); self.assertGreaterEqual(sum(len(v) for v in w.INDEX.values()),50)
 def test_gates(self):
  self.assertFalse(any(w.GATES.values()))
 def test_ember_req(self):
  r=w.ember_request([{"role":"user","content":"hi"}],tools=[{"type":"function"}],schema={"type":"object"})
  self.assertIn("api.meta.ai",r["url"]); self.assertIn("tool_loop",r)
 def test_retry(self):
  self.assertFalse(w.retry_policy(404,0)["retry"]); self.assertTrue(w.retry_policy(500,1)["retry"])
 def test_edit(self):
  self.assertTrue(w.validated_edit("a b","b","c")["ok"]); self.assertFalse(w.validated_edit("a a","a","c")["ok"])
 def test_audit(self):
  l=w.AuditLog(); l.append({"x":1}); self.assertTrue(l.replay()["valid"])
  l.entries[0]["event"]={"x":9}; self.assertFalse(l.replay()["valid"])
 def test_modalities(self):
  for k in ("image","voice","sam","image_video","realtime_voice"):
   self.assertTrue(w.modality_adapter(k)["ok"])
 def test_context(self):
  self.assertEqual(w.manage_context(list(range(30)))["summarized"],10)
 def test_benchmark(self):
  b=w.benchmark(); self.assertTrue(all(b[k] for k in
   ("validated_edit_ok","validated_edit_reject_ambiguous","audit_replay_valid","retry_client_error","structured_valid")))
 def test_run(self):
  self.assertEqual(w.run()["wave"],48)
if __name__=="__main__": unittest.main()
