import random, sys, unittest
from pathlib import Path
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))
import metaforge as mf


class TestMetaForge(unittest.TestCase):
    def test_evaluate_known_program(self):
        prog = ("add", ("sq", ("var",)), ("const", 1.0))  # x^2 + 1
        self.assertAlmostEqual(mf.evaluate(prog, 3.0), 10.0)

    def test_protected_division_never_crashes(self):
        prog = ("pdiv", ("var",), ("const", 0.0))
        self.assertEqual(mf.evaluate(prog, 5.0), 5.0)

    def test_bandit_learns_to_prefer_rewarding_operator(self):
        bandit = mf.OperatorBandit()
        for _ in range(50):
            bandit.update("recombine", 0.2)
            for op in ("simplify", "explore", "tune"):
                bandit.update(op, -0.05)
        rng = random.Random(0)
        picks = [bandit.choose(rng, epsilon=0.0) for _ in range(20)]
        self.assertEqual(picks.count("recombine"), 20)

    def test_evolution_improves_and_generalises(self):
        rng = random.Random(7)
        task = mf.make_tasks(rng)[0]
        result = mf.evolve(task, mf.OperatorBandit(), rng, generations=40)
        self.assertGreater(result["held_out_test_fitness"], 0.8)

    def test_sustained_low_diversity_increases_mutation_pressure(self):
        rng = random.Random(8)
        task = mf.Task("constant", "constant fitness", [], [])

        def identity(_rng, prog, _mate=None):
            return prog

        with patch.object(mf, "random_tree", return_value=("var",)), \
                patch.object(mf, "fitness", return_value=1.0), \
                patch.dict(mf.OPERATORS, {name: identity for name in mf.OPERATORS}):
            result = mf.evolve(
                task, mf.OperatorBandit(), rng, generations=3, population=40)

        self.assertTrue(
            any("low diversity" in line for line in result["reflection_log"]))

    def test_meta_memory_round_trip_preserves_learning(self):
        bandit = mf.OperatorBandit()
        bandit.update("recombine", 0.2, contexts=["weights:late"])
        bandit.update("explore", -0.05, contexts=["weights:late"])
        for _ in range(10):
            bandit.record_strategy(
                ["weights:late"], ("explore", "tune"), 0.2)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.json"
            bandit.save(path)
            restored = mf.OperatorBandit.load(path)
        self.assertEqual(restored.to_dict(), bandit.to_dict())

    def test_invalid_meta_memory_snapshot_is_rejected(self):
        with self.assertRaises(ValueError):
            mf.OperatorBandit.from_dict({"schema": "other", "version": 1})

    def test_expression_archive_descriptor_is_stable(self):
        small = ("var",)
        complex_prog = ("add",
                        ("sin", ("var",)),
                        ("mul", ("const", 1.0), ("cos", ("var",))))
        small_descriptor = mf.expression_descriptor(small)
        complex_descriptor = mf.expression_descriptor(complex_prog)
        self.assertEqual(small_descriptor, mf.expression_descriptor(("var",)))
        self.assertNotEqual(small_descriptor, complex_descriptor)

    def test_successful_operator_sequences_are_replayed(self):
        bandit = mf.OperatorBandit()
        contexts = ["expression:late"]
        for _ in range(12):
            bandit.record_strategy(
                contexts, ("explore", "simplify"), 0.2)
        rng = random.Random(0)
        replayed = None
        for _ in range(30):
            replayed = bandit.choose_strategy(
                rng, contexts, replay_probability=1.0)
            if replayed:
                break
        self.assertEqual(replayed, ("explore", "simplify"))


if __name__ == "__main__":
    unittest.main()
