import math,sys,unittest
sys.path.insert(0,'.')
from wave8_neural import *
class T(unittest.TestCase):
    def setUp(self):
        self.X=[[x/10] for x in range(-30,31)]
        self.y=[math.sin(v[0])+v[0]**2/4 for v in self.X]
    def test_kan(self):
        k=KAN(1).fit(self.X[::2],self.y[::2])
        self.assertLess(mse(k.predict(self.X[1::2]),self.y[1::2]),0.01)
    def test_moe(self):
        m=TinyMoE(4,1).fit(self.X[::2],self.y[::2],epochs=10)
        self.assertLess(mse(m.predict(self.X[1::2]),self.y[1::2]),0.05)
    def test_attention(self):
        Q=[[1,0],[0,1]]; K=[[1,0],[0,1]]; V=[[1,2],[3,4]]
        out=attention(Q,K,V); self.assertEqual(len(out),2)
        self.assertGreater(out[0][0],out[1][0]-2)
        self.assertEqual(len(linear_attention(Q,K,V)),2)
    def test_spiking(self):
        s=SpikingNet(16,1); out=s.run([2.0]*20)
        self.assertEqual(len(out),20); self.assertGreater(s.spikes,0)
    def test_liquid_reservoir(self):
        seq=[math.sin(t/5) for t in range(80)]
        for cls in (LiquidNet,Reservoir):
            net=cls(seed=1); net.fit_readout(seq[:50],seq[1:51])
            pred=net.predict_seq(seq[50:-1])
            self.assertLess(mse(pred,seq[51:]),0.2)
    def test_ode(self):
        traj=[[math.cos(t/10),math.sin(t/10)] for t in range(60)]
        ode=NeuralODELite(2).fit(traj,0.1); pred=ode.integrate(traj[0],59,0.1)
        self.assertLess(mse([p[0] for p in pred],[t[0] for t in traj]),0.02)
    def test_quant_prune(self):
        w=[i/10-5 for i in range(100)]; q,bits=quantize(w,8)
        self.assertLess(mse(q,w),0.001); self.assertEqual(bits,800)
        p=prune(w,0.5); self.assertGreaterEqual(sum(1 for v in p if v==0),40)
    def test_benchmark_small(self):
        b=benchmark_neural(seeds=2); self.assertIn('kan_vs_mlp',b)
if __name__=='__main__': unittest.main()
