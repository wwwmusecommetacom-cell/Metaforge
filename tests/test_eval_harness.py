import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import eval_harness as eh


class TestGoldenDataset(unittest.TestCase):
    def test_splits_hash_and_jsonl_roundtrip(self):
        dataset = eh.GoldenDataset("demo")
        dataset.add("c1", "dev", text="hello")
        dataset.add("c2", "held_out", text="world")
        self.assertEqual(len(dataset.split("held_out")), 1)
        with self.assertRaises(ValueError):
            dataset.add("c1", "dev")
        with self.assertRaises(ValueError):
            dataset.add("c3", "secret_split")
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "golden.jsonl")
            dataset.to_jsonl(path)
            loaded = eh.GoldenDataset.from_jsonl("demo", path)
            self.assertEqual(loaded.content_hash(), dataset.content_hash())


class TestMetrics(unittest.TestCase):
    def test_precision_recall(self):
        metrics = eh.precision_recall(
            [True, True, False, False], [True, False, True, False])
        self.assertEqual(metrics["precision"], 0.5)
        self.assertEqual(metrics["recall"], 0.5)

    def test_retrieval_metrics(self):
        self.assertEqual(eh.recall_at_k(["a", "b", "c"], {"b", "d"}, 2), 0.5)
        self.assertEqual(
            eh.mean_reciprocal_rank([["a", "b"], ["c"]], [{"b"}, {"c"}]),
            0.75)


class TestPairedStats(unittest.TestCase):
    def test_bootstrap_ci_contains_mean(self):
        stats = eh.bootstrap_ci([0.01, 0.02, -0.005, 0.03, 0.015])
        self.assertLessEqual(stats["ci_low"], stats["mean"])
        self.assertGreaterEqual(stats["ci_high"], stats["mean"])
        self.assertEqual(stats["n"], 5)

    def test_sign_test(self):
        result = eh.sign_test([0.1] * 9 + [-0.1])
        self.assertEqual(result["wins"], 9)
        self.assertLess(result["p_value"], 0.05)
        self.assertEqual(eh.sign_test([0.0, 0.0])["p_value"], 1.0)

    def test_pareto_configurations(self):
        configs = [
            {"name": "fast", "accuracy": 0.9, "cost": 1, "latency_ms": 10},
            {"name": "slow-bad", "accuracy": 0.8, "cost": 5,
             "latency_ms": 100},
            {"name": "best", "accuracy": 0.99, "cost": 10,
             "latency_ms": 50},
        ]
        names = {c["name"] for c in eh.pareto_configurations(configs)}
        self.assertEqual(names, {"fast", "best"})


class TestRegressionGate(unittest.TestCase):
    def test_gate_passes_and_fails(self):
        baseline = {"fitness": 0.95, "f1": 1.0}
        self.assertTrue(eh.regression_gate(
            {"fitness": 0.949, "f1": 1.0}, baseline)["passed"])
        failed = eh.regression_gate({"fitness": 0.80, "f1": 1.0}, baseline)
        self.assertFalse(failed["passed"])
        self.assertEqual(failed["failures"][0]["metric"], "fitness")
        missing = eh.regression_gate({"fitness": 0.95}, baseline)
        self.assertFalse(missing["passed"])


class TestComponentEvals(unittest.TestCase):
    def test_guardrail_golden_set(self):
        report = eh.component_evals()
        self.assertEqual(report["guardrails"]["f1"], 1.0)
        self.assertGreater(report["schema_validity_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
