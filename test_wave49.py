import json, unittest, wave49_glimmer as w
class T(unittest.TestCase):
 def test_config_defaults(self):
  c=w.config({}); self.assertEqual(c["model"],"meta-models/Muse-Glimmer-1.5-30B")
  self.assertFalse(c["endpoint_configured"])
 def test_sampling(self):
  b=w.build_request("hi")["body"]
  self.assertEqual((b["temperature"],b["top_p"],b["top_k"],b["reasoning_effort"]),(1.0,0.95,64,"xhigh"))
 def test_reasoning_validation(self):
  with self.assertRaises(ValueError): w.build_request("hi",reasoning_effort="max")
 def test_multimodal(self):
  p=w.multimodal_content("t",["i.png"],["v.mp4"])
  self.assertEqual([x["type"] for x in p],["text","image_url","video_url"])
 def test_mock_chat(self):
  mock=lambda u,d,h,t: json.dumps({"choices":[{"message":{"content":"ok"}}]}).encode()
  r=w.chat("hi",env={"METAFORGE_GLIMMER_ENDPOINT":"http://x/v1"},opener=mock)
  self.assertTrue(r["ok"]); self.assertEqual(r["spent_usd"],0.0)
 def test_chat_failure_fallback(self):
  def boom(u,d,h,t): raise OSError("down")
  self.assertFalse(w.chat("hi",opener=boom)["ok"])
 def test_route_auto_no_endpoint_local(self):
  r=w.route("Who are you?",mode="auto",env={})
  self.assertEqual(r["brain"],"local")
 def test_route_glimmer_mock(self):
  mock=lambda u,d,h,t: json.dumps({"choices":[{"message":{"content":"glimmer"}}]}).encode()
  r=w.route("hi",mode="glimmer",env={"METAFORGE_GLIMMER_ENDPOINT":"http://x/v1"},opener=mock)
  self.assertEqual(r["brain"],"glimmer")
 def test_hardware_honest(self):
  h=w.hardware_plan(); self.assertFalse(h["vm_can_run"]); self.assertFalse(h["phone_can_run"])
  self.assertIn("INT4",w.hardware_plan(24)["fits"]); self.assertEqual(w.hardware_plan(8)["fits"],[])
 def test_gates_and_benchmark(self):
  self.assertFalse(any(w.GATES.values())); b=w.benchmark()
  self.assertTrue(b["mock_chat_ok"] and b["sampling"])
 def test_nexus_seed(self):
  self.assertEqual(w.nexus_agent()["agent_id"],"glimmer-brain")
  import wave43_nexus as n; self.assertIn("glimmer-brain",n.seed_registry().agents)
 def test_trigger(self):
  import wave31_triggers as t; r=t.run_trigger("wave49")
  self.assertTrue(r["ok"]); self.assertEqual(r["result"]["wave"],49)
if __name__=="__main__": unittest.main()
