import unittest

from wave21_cross_domain import (
    DOMAINS, PROTOTYPES, CrossDomainCore, DomainAdapter, MetaLearner,
    SharedKnowledgeGraph, benchmark, build_shared_knowledge, make_task,
)


class TestWave21(unittest.TestCase):
    def test_seven_domains(self):
        self.assertEqual(len(DOMAINS), 7)
        for d in ("math", "physics", "biology", "language", "logic",
                  "code", "finance"):
            self.assertIn(d, DOMAINS)

    def test_tasks_all_domains(self):
        for d in DOMAINS:
            t = make_task(d, "logistic", 1, n=20)
            self.assertEqual(len(t.xs), 20)

    def test_shared_graph(self):
        lib, graph = build_shared_knowledge(0)
        self.assertEqual(graph.shared_concepts("math", "physics"),
                         set(PROTOTYPES))
        self.assertIsNotNone(graph.best_source("finance"))

    def test_adapter_clamped(self):
        ad = DomainAdapter().fit([1.0, 1.0, 1.0], [0.0, 5.0, 10.0])
        self.assertLessEqual(abs(ad.scale), 3.0)
        self.assertLessEqual(abs(ad.offset), 1.0)

    def test_library_learns_prototypes(self):
        lib, _ = build_shared_knowledge(0)
        self.assertEqual(set(lib.prototypes), set(PROTOTYPES))

    def test_transfer_and_gate(self):
        lib, graph = build_shared_knowledge(0)
        learner = MetaLearner(lib, graph)
        task = make_task("finance", "exponential", 7, n=40)
        f, name = learner.adapt_gated(task.xs[::7], task.ys[::7],
                                      task.xs[1::7], task.ys[1::7])
        self.assertTrue(callable(f))
        self.assertTrue(name)

    def test_benchmark_transfer_beats_baseline_mean(self):
        r = benchmark(range(40))
        self.assertLess(r["transfer_mse"], r["baseline_mse"])
        self.assertLess(r["gated_mse"], r["transfer_mse"])
        self.assertGreater(r["mse_saved_ci95"][0], 0)

    def test_core_tick_gates(self):
        e = CrossDomainCore().tick()
        self.assertTrue(e["god_first"])
        self.assertFalse(e["auto_send"])
        self.assertFalse(e["auto_deploy"])


if __name__ == "__main__":
    unittest.main()
