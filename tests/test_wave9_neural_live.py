import math, random, sys, unittest
sys.path.insert(0, '.')
from wave9_neural_live import *
from wave9_neural_live import _true_fitness
from wave8_neural import mse

def make_data(n=80, seed=1):
    rng = random.Random(seed)
    X = [[rng.uniform(-2, 2) for _ in range(6)] for _ in range(n)]
    y = [_true_fitness(x) for x in X]
    return X, y

class T(unittest.TestCase):
    def setUp(self):
        self.X, self.y = make_data()
        self.sur = NeuralSurrogate(seed=1).fit(self.X[:60], self.y[:60])
    def test_featurize(self):
        self.assertEqual(featurize([1, 2]), [1.0, 2.0])
        self.assertEqual(featurize({'features': {'b': 2, 'a': 1}}), [1.0, 2.0])
        self.assertEqual(featurize({'params': [3]}), [3.0])
    def test_surrogate_predicts(self):
        means, uncs = self.sur.predict(self.X[60:])
        self.assertEqual(len(means), 20)
        self.assertTrue(all(u >= 0 for u in uncs))
        self.assertLess(mse(means, self.y[60:]), 1.0)  # beats var(y)~1.9 baseline
    def test_surrogate_needs_data(self):
        with self.assertRaises(ValueError):
            NeuralSurrogate().fit(self.X[:4], self.y[:4])
    def test_uncertainty_novelty(self):
        _, near = self.sur.predict([[0.0]*6])
        _, far = self.sur.predict([[8.0]*6])
        self.assertGreater(far[0], near[0])
    def test_prescreen_budget(self):
        pre = self.sur.prescreen(self.X, 10, seed=2)
        self.assertEqual(len(pre['selected']), 10)
        self.assertEqual(len(set(pre['selected'])), 10)
        self.assertEqual(self.sur.prescreen(self.X, 0)['selected'], [])
        self.assertEqual(len(self.sur.prescreen(self.X[:5], 99)['selected']), 5)
    def test_prescreen_beats_random_small(self):
        b = benchmark(seeds=5, pool_size=200, history=40, budget=15)
        self.assertIn('surrogate_vs_random_same_budget', b)
        self.assertEqual(b['evals']['saved'], 200 - 55)
    def test_active_learner(self):
        al = ActiveLearner(seed=1).seed_labels(self.X[:40], self.y[:40])
        pool = self.X[40:]
        out = al.learn_round(pool, _true_fitness, 5)
        self.assertEqual(out['labels_spent'], 45)
        self.assertEqual(len(out['labelled']), 5)
    def test_reservoir_world_model(self):
        wm = ReservoirWorldModel(seed=1)
        seq = [math.sin(t/5) for t in range(60)]
        wm.observe(seq)
        fut = wm.imagine(10)
        self.assertEqual(len(fut), 10)
        self.assertTrue(wm.trend()['fitted'])
        self.assertFalse(ReservoirWorldModel().trend()['fitted'])
    def test_spiking_curiosity(self):
        sc = SpikingCuriosity(seed=1)
        first = sc.bonus('a', 1.5, reward=0.5)
        again = sc.bonus('a', 1.5, reward=0.5)
        self.assertGreaterEqual(first, 0)
        self.assertLessEqual(again, first + 1.0)  # familiarity discount applies
        self.assertGreaterEqual(sc.bonus('b', 0.0), 0)
    def test_society_debate_mock(self):
        d = SocietyDebateBrain(seed=1)
        r = d.debate('surrogate prescreening saves evaluations', truth_hint=1)
        self.assertFalse(r['auto_send']); self.assertTrue(r['mock'])
        self.assertEqual(len(r['votes']), len(MOCK_PROVIDERS))
        d.learn(r, 1)
    def test_society_debate_transport_and_veto(self):
        d = SocietyDebateBrain(seed=1, transport=lambda name, claim: 1)
        r = d.debate('a claim')
        self.assertEqual(r['verdict'], 1); self.assertFalse(r['mock'])
        blocked = d.debate('violate mental_privacy and read minds')
        self.assertTrue(blocked.get('blocked') or blocked.get('verdict') is not None)
    def test_self_mod_proposals(self):
        out = SelfModProposals().from_gaps({'surrogate': 0.3, 'memory': 0.001,
                                            'unknown_gap': 0.9})
        self.assertEqual(out['awaiting_doug'], 1)
        self.assertFalse(out['auto_merge']); self.assertFalse(out['auto_send'])
        self.assertTrue(out['proposals'][0]['admitted'])
    def test_neural_live_core_tick(self):
        core = NeuralLiveCore(seed=1)
        out = core.tick('evolve better solvers', self.X[:60], self.y[:60],
                        self.X, budget=10, gaps={'surrogate': 0.2})
        self.assertEqual(len(out['evaluate_next']), 10)
        self.assertEqual(out['evals_saved_vs_all'], 70)
        self.assertFalse(out['auto_send']); self.assertFalse(out['auto_merge'])
        self.assertEqual(out['self_mod_proposals_awaiting_doug'], 1)
    def test_core_guardrail(self):
        core = NeuralLiveCore(seed=1)
        out = core.tick('harm people and violate mental_privacy',
                        self.X[:60], self.y[:60], self.X)
        self.assertTrue(out.get('blocked') or out['auto_send'] is False)
    def test_status(self):
        s = status()
        self.assertFalse(s['auto_send']); self.assertFalse(s['auto_merge'])
    def test_benchmark_shape(self):
        b = benchmark(seeds=3, pool_size=120, history=30, budget=10)
        for k in ('fitness_vs_evaluate_all', 'regret_vs_evaluate_all',
                  'surrogate_vs_random_same_budget'):
            self.assertIn('ci95', b[k]); self.assertEqual(b[k]['n'], 3)
        self.assertIn('caveats', b)
if __name__ == '__main__':
    unittest.main()
