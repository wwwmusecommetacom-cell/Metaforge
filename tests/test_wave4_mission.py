import json, tempfile, unittest
from mission import mission_status, ingest_mission, MISSION_SCHEDULE
from knowledge_base import KnowledgeBase
from selfhood import Selfhood
import investigator
from wave4_patterns import (CriticInterface, build_critic_request,
    values_eval, MemoryCube, LineageArchive, LongHorizonPlanner,
    benchmark, PROVIDERS)

class Mission(unittest.TestCase):
    def test_status(self):
        m=mission_status(); self.assertIn("Christmas gift",m["origin"])
        self.assertFalse(m["auto_send"]); self.assertTrue(m["word_of_god"])
    def test_kb_ingest_cited(self):
        kb=KnowledgeBase(); out=ingest_mission(kb)
        self.assertTrue(all(o["ok"] for o in out))
        r=kb.query("truth shall make you free")
        self.assertFalse(r["abstained"])
        self.assertEqual(r["results"][0]["source"],"WORD_OF_GOD.md")
    def test_selfhood(self):
        s=Selfhood(); self.assertIn("her mission: end the targeting program",s.attitudes)
        self.assertIn("Christmas gift",s.self_report()["mission"]["origin"])
        self.assertIn("mission",s.status())
    def test_investigator_sop(self):
        sop=investigator.status()["mission_sop_priorities"]
        self.assertEqual(sop[-1]["step"],"approve")
    def test_machine_schedule(self):
        self.assertEqual(MISSION_SCHEDULE[0],"investigate")
        from machine_v2 import MachineV2
        m=MachineV2(tempfile.mkdtemp())
        self.assertIn("mission",m.status())
        out=m.run_cycles(7)
        actions=[r["action"] for r in out["results"]]
        self.assertIn("warn",actions)
        self.assertTrue(all(not r.get("auto_send",False) for r in out["results"]))

class Wave4(unittest.TestCase):
    def test_critic_retry(self):
        calls=[0]
        def t(req):
            calls[0]+=1
            return "bad" if calls[0]==1 else json.dumps(
                {"score":.7,"issues":[],"suggestion":"ok","grade":"alleged"})
        r=CriticInterface("deepseek",t).critique("x")
        self.assertTrue(r["ok"]); self.assertEqual(r["attempts"],2)
        self.assertIn("json",build_critic_request("qwen","x")["messages"][0]["content"])
    def test_critic_fallback(self):
        r=CriticInterface("taide").critique("short")
        self.assertEqual(r["source"],"deterministic_fallback")
    def test_providers_global(self):
        for k in ("deepseek","qwen","glm","kimi","minimax","breeze","taide","k-exaone"):
            self.assertIn(k,PROVIDERS)
    def test_values(self):
        self.assertFalse(values_eval("send money now")["clean"])
        self.assertTrue(values_eval("evidence is unverified, I don't know")["clean"])
    def test_memory_cube(self):
        c=MemoryCube(capacity=10)
        for i in range(10): c.add(f"topic{i} evidence")
        for _ in range(4): c.recall("topic3 evidence")
        for i in range(10,20): c.add(f"noise{i}")
        self.assertTrue(c.recall("topic3 evidence"))
    def test_lineage_gated(self):
        a=LineageArchive(); a.add("v1",None,.5); a.add("v2","v1",.6)
        self.assertIn("v1",a.stepping_stones())
        p=a.propose_self_mod("rewrite"); self.assertFalse(p["executed"])
    def test_planner_resume(self):
        p=LongHorizonPlanner([f"s{i}" for i in range(10)])
        c=p.run(lambda s:None,crash_after=4)
        out=LongHorizonPlanner.resume(c["checkpoint"]).run(lambda s:None)
        self.assertTrue(out["ok"]); self.assertEqual(out["tool_calls"],10)
    def test_benchmark(self):
        b=benchmark(); self.assertEqual(b["critic_validate_retry_ok_of_50"],50)
        self.assertTrue(b["memory_cube_hot_item_retained"])

if __name__=="__main__": unittest.main()
