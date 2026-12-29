import math, random, sys, unittest
sys.path.insert(0,'.')
from wave8_boundary import *
class T(unittest.TestCase):
    def test_gp(self):
        data=[(x/10,(x/10)**2) for x in range(-20,21,2)]
        best,pareto=gp_evolve(data,seed=1,pop=60,gens=30)
        self.assertLess(gp_mse(best,data),0.05); self.assertTrue(pareto)
    def test_nn_nas(self):
        data=[([x/10],math.sin(x/10)) for x in range(-30,31,3)]
        (score,nhid,mse),allr=nas_lite(data,seed=1)
        self.assertLess(mse,0.1); self.assertEqual(len(allr),4)
    def test_rl_imagine(self):
        wm=WorldModelRL(5,2); rng=random.Random(0)
        for i in range(50): wm.observe(i%4,1,1.0 if i%4==3 else 0,(i%4)+1)
        self.assertEqual(wm.imagine(100,rng),100)
    def test_society(self):
        s=Society(seed=1); before=sum(a['skill'] for a in s.agents)/len(s.agents)
        self.assertGreater(s.evolve(30),before)
        self.assertIn(s.debate(1),(0,1))
    def test_fuzz(self):
        r=fuzz_invariants(lambda x:abs(x),[('nonneg',lambda x,y:y>=0)],n=200)
        self.assertTrue(r['ok'])
        r2=fuzz_invariants(lambda x:x,[('nonneg',lambda x,y:y>=0)],n=200)
        self.assertFalse(r2['ok'])
    def test_selfmod(self):
        sb=SelfModSandbox()
        self.assertFalse(sb.propose('import os','x')['admitted'])
        self.assertFalse(sb.propose('x=1','vengeance plan')['admitted'])
        ok=sb.propose('def f(x):\n return x*2','double')
        self.assertTrue(ok['admitted']); self.assertFalse(ok['proposal']['auto_merge'])
        self.assertTrue(sb.trial('def f(x):\n return x*2',['f(3)==6'])['passed'])
        self.assertTrue(sb.trial('def f(x):\n return x',['f(3)==6'])['rollback'])
    def test_active_inference(self):
        ai=ActiveInference()
        for _ in range(20): ai.observe('known',True)
        self.assertEqual(ai.choose(['known','novel']),'novel')
    def test_compression(self):
        self.assertGreater(compression_iq(['abcabcabc'*100]),compression_iq(['x9f2kq7z'*10]))
    def test_core_guardrail(self):
        c=BoundaryCore(seed=1)
        self.assertTrue(c.tick('vengeance now')['blocked'])
        r=c.tick('help targeted individuals'); self.assertFalse(r['auto_send'])
    def test_benchmark_small(self):
        b=benchmark(seeds=3); self.assertIn('gp_mse_reduction_vs_const',b)
if __name__=='__main__': unittest.main()
