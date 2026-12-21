import random, unittest
from global_patterns import (OperatorBanditUCB, NoveltyGate, merge_genomes,
    random_recipe, de_child, SOPPipeline, Role, Msg, MessageBus,
    evolve_wave3, status)
from domains import make_knapsack

class TestGlobalPatterns(unittest.TestCase):
    def test_ucb_tries_all_then_exploits(self):
        b = OperatorBanditUCB(["a", "b"]); rng = random.Random(0)
        seen = {b.choose(rng)}
        b.update("a", 1.0); seen.add(b.choose(rng)); b.update("b", 0.0)
        self.assertEqual(seen, {"a", "b"})
        for _ in range(20):
            op = b.choose(rng); b.update(op, 1.0 if op == "a" else 0.0)
        self.assertGreater(b.pulls["a"], b.pulls["b"])

    def test_novelty_gate_rejects_duplicates(self):
        g = NoveltyGate(max_per_key=2)
        self.assertTrue(g.accept([0.11, 0.22])); self.assertTrue(g.accept([0.12, 0.21]))
        self.assertFalse(g.accept([0.1, 0.2])); self.assertEqual(g.rejected, 1)

    def test_merge_recipe_weighted(self):
        out = merge_genomes([[1.0, 0.0], [0.0, 2.0]], [[1, 0], [0, 1]])
        self.assertEqual(out, [1.0, 2.0])
        r = random_recipe(random.Random(1), 4, 3)
        self.assertEqual(len(r), 4)

    def test_de_child_bounded(self):
        rng = random.Random(2)
        c = de_child(rng, [0]*4, [3]*4, [-3]*4, [3]*4)
        self.assertTrue(all(-3 <= w <= 3 for w in c))

    def test_sop_pipeline_order_and_validation(self):
        pipe = SOPPipeline([Role("a", "x", "seed"), Role("b", "y", "x")])
        out = pipe.run({"a": lambda s: {"kind": "x"},
                        "b": lambda s: {"kind": "y"}}, {})
        self.assertEqual(out["kind"], "y")
        with self.assertRaises(ValueError):
            pipe.run({"a": lambda s: {"kind": "wrong"},
                      "b": lambda s: {"kind": "y"}}, {})

    def test_msg_bus_explicit(self):
        bus = MessageBus(); got = []
        bus.send(Msg("a", "b", "ping", {"n": 1}))
        bus.deliver({"b": lambda m: got.append(m.content["n"]) or
                     [Msg("b", "a", "pong", {})], "a": lambda m: []})
        self.assertEqual(got, [1])
        self.assertEqual(bus.log[0], ("a", "b", "ping"))

    def test_evolve_wave3_smoke(self):
        task = make_knapsack(random.Random(3))
        r = evolve_wave3(task, random.Random(3), generations=5, population=20)
        self.assertTrue(0 <= r["held_out"] <= 1)
        self.assertGreater(r["archive_cells"], 0)

    def test_status_no_auto_send(self):
        self.assertFalse(status()["auto_send"])

if __name__ == "__main__":
    unittest.main()
