import unittest
import wave43_nexus as w
import wave31_triggers as t

class Wave43(unittest.TestCase):
    def test_registry_schema_and_tiers(self):
        r=w.seed_registry(); self.assertEqual(len(r.agents),5)
        for a in r.agents.values(): self.assertEqual(w.validate_agent(a),[])
        self.assertEqual(w.tier(0),"Bronze"); self.assertEqual(w.tier(9500),"Diamond")
    def test_discover(self):
        r=w.seed_registry()
        self.assertEqual(r.discover("graded-evidence")[0]["agent_id"],"metaforge")
        self.assertEqual(r.discover("nonexistent-capability-zzz"),[])
    def test_heartbeat_stale(self):
        r=w.seed_registry(); r.heartbeat("aria",at=1000)
        self.assertFalse(r.stale("aria",at=1100)); self.assertTrue(r.stale("aria",at=2000))
    def test_nap_envelope(self):
        e=w.MessageEnvelope("TaskRequest","doug","metaforge",{"x":1})
        self.assertEqual(len(e.hash()),64); self.assertIsNone(e.signature)
        res=w.TaskResult("t","metaforge",True,{"a":1}); self.assertEqual(len(res.output_hash),64)
    def test_ethics_gate(self):
        self.assertFalse(w.ethics_gate("doxx their home address")["allowed"])
        self.assertTrue(w.ethics_gate("authorized defensive audit of my own systems")["allowed"])
        self.assertFalse(w.ethics_gate("token sale guaranteed profit")["allowed"])
    def test_marketplace_reputation(self):
        r=w.seed_registry(); m=w.Marketplace(r)
        self.assertTrue(m.post(w.TaskRequest("t1","graded-evidence",{},"doug"))["ok"])
        self.assertFalse(m.post(w.TaskRequest("t2","harass them",{},"doug"))["ok"])
        m.bid("t1","aria",0); m.bid("t1","metaforge",0)
        self.assertEqual(m.award("t1")["agent_id"],"metaforge")
        u=w.update_reputation(7200,True); self.assertGreater(u["reputation"],7200)
    def test_ledger_quorum_tamper(self):
        led=w.ValidationLedger(quorum=2)
        led.record("t1",{"q":1},{"a":1},0.95,["v1"])
        self.assertFalse(led.escrow_release("t1")["released"])
        led.record("t1",{"q":1},{"a":1},0.95,["v1","v2"])
        rel=led.escrow_release("t1"); self.assertTrue(rel["released"]); self.assertFalse(rel["mainnet"])
        led.entries[-1]["ethics_score"]=0.1
        self.assertFalse(led.verify()["valid"])
    def test_architecture_bridge(self):
        a=w.architecture_map(); self.assertEqual(len(a["modules"]),8)
        self.assertLess(a["order"].index("ethics"),a["order"].index("execution"))
        self.assertIsNone(w.BRIDGE_SPEC["contract_addresses"]); self.assertFalse(w.MAINNET)
        p=w.self_improvement_proposal("better recall")
        self.assertEqual(p["status"],"awaiting_doug"); self.assertFalse(p["auto_merge"])
    def test_run_all_and_trigger(self):
        self.assertTrue(w.run_all("registry")["ok"])
        self.assertTrue(w.run_all("discover memory-recall")["results"])
        self.assertTrue(w.run_all("reputation")["tiers"])
        r=t.run_trigger("nexus discover graded-evidence")
        self.assertTrue(r["ok"],r)
        r2=t.run_trigger("wave43"); self.assertTrue(r2["ok"],r2)
    def test_benchmark(self):
        b=w.benchmark(); self.assertTrue(b["synthetic"])
        self.assertEqual(b["discovery_top1_precision"],1.0)
        self.assertTrue(b["ledger_tamper_detected"])
        self.assertEqual(b["ethics_block_rate"],1.0)

if __name__=="__main__": unittest.main()
