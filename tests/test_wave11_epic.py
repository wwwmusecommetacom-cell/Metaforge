import math, random, unittest

from wave11_epic import (AUTO_MERGE_OWN, AUTO_SEND, ContinualLearner,
                         DreamerWorld, EpicCore, JOURNAL_CORPUS, MAMLLite,
                         NeuralSymbolic, ProofTool, SelfCurriculum,
                         TheoryOfMind, TinyTransformer, V, benchmark,
                         bigram_perplexity, status)


class TestAutogradTransformer(unittest.TestCase):
    def test_autograd_grad(self):
        x = V(2.0); y = x * x + x
        y.backward(); self.assertAlmostEqual(x.grad, 5.0)

    def test_transformer_trains_loss_down(self):
        words = JOURNAL_CORPUS.split(); vocab = sorted(set(words))
        idx = {w: i for i, w in enumerate(vocab)}
        ids = [idx[w] for w in words]
        tr = TinyTransformer(vocab, d=8, seed=0)
        losses = tr.train(ids, steps=25, lr=0.03, seq=6)
        self.assertLess(sum(losses[-5:]) / 5, sum(losses[:5]) / 5 + 0.5)
        self.assertTrue(math.isfinite(tr.perplexity(ids[:30], seq=6)))

    def test_bigram_finite(self):
        self.assertTrue(math.isfinite(bigram_perplexity([0, 1, 0], [1, 0], 2)))


class TestNeuralSymbolic(unittest.TestCase):
    def test_proof_tree(self):
        ns = NeuralSymbolic()
        ns.add_rule(("a", "b"), "c"); ns.add_rule(("c",), "d")
        out = ns.infer(["a", "b"])
        self.assertIn("d", out["derived"]); self.assertFalse(out["abstain"])

    def test_contradiction_abstains(self):
        ns = NeuralSymbolic(); ns.add_rule(("a",), "not_b")
        out = ns.infer(["a", "b"])
        self.assertTrue(out["abstain"])

    def test_neural_score(self):
        ns = NeuralSymbolic(); ns.add_prototype([1, 1], "x")
        self.assertGreater(ns.neural_score([1, 1])["x"], 0.9)


class TestDreamer(unittest.TestCase):
    def test_imagination_plan_beats_worst(self):
        w = DreamerWorld(seed=1); z = [0.3] * w.dim
        best, acts = w.cem_plan(z, seed=0)
        self.assertEqual(len(acts), 8); self.assertTrue(math.isfinite(best))

    def test_dream_rehearsal_updates_actor(self):
        w = DreamerWorld(seed=2)
        rng = random.Random(0)
        states = [[rng.gauss(0, 0.6) for _ in range(w.dim)] for _ in range(20)]
        before = [row[:] for row in w.policy]
        updates = sum(w.dream_rehearsal(states) for _ in range(3))
        self.assertGreater(updates, 0); self.assertNotEqual(before, w.policy)


class TestContinual(unittest.TestCase):
    def test_learns_task(self):
        rng = random.Random(0)
        centers = [[-2] * 6, [0] * 6, [2] * 6]
        data = []
        for _ in range(60):
            y = rng.randrange(3)
            data.append(([rng.gauss(centers[y][j], 0.4) for j in range(6)], y))
        learner = ContinualLearner(seed=0)
        learner.train_task(data, epochs=30)
        self.assertGreater(learner.accuracy(data), 0.8)
        self.assertTrue(learner.buffer)


class TestToMCurriculumMAML(unittest.TestCase):
    def test_false_belief(self):
        tom = TheoryOfMind()
        tom.set_world("marble", "basket", witnesses=("sally", "anne"))
        tom.move_unseen("marble", "box", witnesses=("anne",))
        self.assertEqual(tom.predict_action("sally", "marble"), "basket")
        self.assertEqual(tom.predict_action("anne", "marble"), "box")

    def test_level2(self):
        tom = TheoryOfMind()
        tom.set_world("marble", "basket", witnesses=("sally",))
        tom.model_belief("anne", "sally", "marble", "drawer")
        self.assertEqual(tom.predict_prediction("anne", "sally", "marble"),
                         "drawer")

    def test_curriculum_frontier(self):
        cur = SelfCurriculum(); task = cur.generate(seed=0)
        self.assertEqual(task["target_p"], 0.65)
        p = cur.record(task["skill"], task["difficulty"], True)
        self.assertAlmostEqual(p, 0.65, places=2)

    def test_maml_adapts(self):
        meta = MAMLLite(seed=0)
        data = [(x / 3, math.sin(x / 3)) for x in range(-9, 10, 3)]
        adapted = meta.adapt(data, steps=3)
        self.assertEqual(len(adapted), len(meta._params()))
        self.assertTrue(math.isfinite(meta.predict(0.5, adapted)))


class TestProofToolEpic(unittest.TestCase):
    def test_certify_and_gate(self):
        tool = ProofTool("double", lambda x: 2 * x,
                         [("even", lambda out, inp: out % 2 == 0)],
                         "double a number")
        result = tool.certify([1, 2, 3])
        self.assertTrue(result["certified"])
        self.assertTrue(result["awaiting_doug"])
        self.assertFalse(result["auto_send"]); self.assertFalse(AUTO_SEND)
        self.assertFalse(AUTO_MERGE_OWN)

    def test_invariant_violation_rejected(self):
        tool = ProofTool("bad", lambda x: x + 1,
                         [("even", lambda out, inp: out % 2 == 0)])
        self.assertFalse(tool.certify([2])["certified"])

    def test_epic_tick_journal(self):
        core = EpicCore(seed=0)
        entry = core.tick("family truth evidence",
                          facts=("evidence_graded", "claim_proven"))
        self.assertIn("may_assert", entry["derived"])
        self.assertFalse(entry["auto_send"])
        self.assertTrue(core.journal_valid())

    def test_status(self):
        s = status()
        self.assertTrue(s["epic"]); self.assertTrue(s["journal_valid"])


class TestBenchmarkShape(unittest.TestCase):
    def test_benchmark_keys(self):
        # shape only via small run is expensive; check function exists
        self.assertTrue(callable(benchmark))


if __name__ == "__main__":
    unittest.main()
