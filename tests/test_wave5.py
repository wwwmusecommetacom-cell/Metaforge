import unittest
from wave5_patterns import (expand_query, GeneCapsuleRegistry, SelfEvolverLoop,
    DualLoopGate, SkillCrystallizer, SubexpressionPool, benchmark, status)
class T(unittest.TestCase):
    def test_expand_zh_ja_ko(self):
        q=expand_query("self-evolution")
        self.assertIn("自我进化",q); self.assertIn("自己進化",q); self.assertIn("자기진화",q)
        self.assertIn("符號迴歸",expand_query("symbolic regression"))
    def test_expand_lang_filter(self):
        self.assertEqual(expand_query("agent",langs=["ja"]),["agent","エージェント"])
    def test_gep_chain(self):
        r=GeneCapsuleRegistry(); r.add_gene("g1","read",0.8); r.add_gene("g2","verify",0.9)
        r.add_capsule("cap",["g1","g2"]); self.assertTrue(r.verify())
        self.assertIsNotNone(r.select("verify"))
        r.events[0]["payload"]={"tampered":1}; self.assertFalse(r.verify())
    def test_agent_evolver(self):
        l=SelfEvolverLoop(); tasks=l.self_question(["math","code"],n=4)
        self.assertEqual(len(tasks),4)
        l.record("math","check units"); nav=l.self_navigate("math:x")
        self.assertEqual(nav["guidance"],"check units")
        credit=l.self_attribute(["a","b","a"],1.0); self.assertGreater(credit["a"],0)
    def test_dual_loop_rollback(self):
        scores={"a":0.5,"b":0.4,"c":0.9}
        g=DualLoopGate(lambda c:scores[c])
        self.assertTrue(g.propose("a")["admitted"])
        self.assertFalse(g.propose("b")["admitted"]); self.assertEqual(g.best,"a")
        self.assertTrue(g.propose("c")["admitted"])
    def test_skill_crystallize(self):
        s=SkillCrystallizer(); self.assertIsNone(s.crystallize("bad",[],success=False))
        s.crystallize("dedup",["normalize","hash"]); s.reuse("dedup"); s.reuse("dedup",False)
        self.assertEqual(s.reliability("dedup"),0.5)
    def test_subexpr_pool(self):
        p=SubexpressionPool(capacity=3)
        for i in range(5): p.observe(f"s{i}",i/5)
        self.assertLessEqual(len(p.counts),3); self.assertIn("s4",p.counts)
        self.assertEqual(len(p.seed_population(10)),10)
    def test_benchmark_status(self):
        b=benchmark(); self.assertGreater(b["native_expansions"],50)
        self.assertGreaterEqual(b["dual_loop_best"],b["accept_last_score"])
        self.assertFalse(status()["auto_send"])
if __name__=="__main__": unittest.main()
