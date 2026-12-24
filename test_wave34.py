import unittest, wave34_self_enhance_v2 as m
class T(unittest.TestCase):
 def test_network_off_default(self):
  s=m.SelfEnhance(); self.assertFalse(s.search.allow_network); self.assertFalse(s.status()["network"])
  self.assertEqual(s.search.search_gap(m.Gap("x","y",.5)),[])
 def test_fixtures_offline(self):
  w=m.WorldSearch(fixtures={"github":[{"source":"github","name":"a/b","url":"u","description":"agent","stars":10,"license":"mit"}]})
  self.assertEqual(len(w.search_gap(m.Gap("agent","y",.5,search_terms=["agent"]))),1)
 def test_license(self):
  self.assertEqual(m.license_verdict("mit")["verdict"],"adoptable-pattern")
  self.assertEqual(m.license_verdict("gpl-3.0")["verdict"],"idea-only")
  self.assertEqual(m.license_verdict("unknown")["risk"],0.9)
 def test_benchmark_top(self):
  b=m.benchmark(); self.assertEqual(b["top_candidate"],"x/evolutionary-algorithm-qd"); self.assertFalse(b["network"])
 def test_propose_doug_gate_no_deadlock(self):
  s=m.SelfEnhance(); g=m.Gap("agent","y",.5,search_terms=["agent"])
  c=m.rank_candidates([{"source":"github","name":"a/agent","url":"u","description":"agent","stars":1,"license":"mit"}],g)[0]
  p=s.propose(g,c); self.assertEqual(p["status"],"awaiting_doug_approval")
  self.assertFalse(p["auto_merge"] or p["auto_send"] or p["executed"]); self.assertTrue(s.verify_chain())
 def test_run_cycle_offline(self):
  r=m.SelfEnhance().run_cycle(investigator_needs=["FOIA tracking"])
  self.assertTrue(r["ok"]); self.assertFalse(r["network"]); self.assertEqual(r["cycle_metrics"]["proposals_created"],0)
 def test_sources(self):
  self.assertEqual([a.source_name for a in m.WorldSearch().search_apis],
   ["github","huggingface","gitee","stackoverflow","pypi"])
 def test_run_all(self):
  r=m.run_all(); self.assertFalse(r["network"]); self.assertTrue(r["status"]["chain_valid"])
if __name__=="__main__": unittest.main()
