"""Wave-2 tests: QD/islands/cascade, GEPA/TextGrad/GRPO, checkpoint/
halving, daemon health. Small budgets; deterministic seeds."""
import json
import random
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

import checkpoint as ck
import daemon
import gepa_reflection as gr
import metaforge as mf
import quality_diversity as qd


def small_task(index=0, seed=1000):
    return mf.make_tasks(random.Random(seed))[index]


class TestMapElites(unittest.TestCase):
    def test_insertion_and_soft_threshold(self):
        archive = qd.MapElitesArchive(alpha=0.3)
        prog = ("add", ("var",), ("const", 1.0))
        first = archive.add(prog, 0.5)
        self.assertTrue(first["new_cell"])
        # Below elite but above annealed threshold after a worse insert:
        archive.add(prog, 0.9)          # threshold -> 0.5+0.3*0.4=0.62
        result = archive.add(prog, 0.7)  # not elite, still improvement
        self.assertFalse(result["accepted"])
        self.assertTrue(result["improved"])
        self.assertEqual(archive.best_fitness, 0.9)  # elite never lost

    def test_qd_score_and_coverage(self):
        archive = qd.MapElitesArchive()
        archive.add(("var",), 0.4)
        archive.add(("sin", ("mul", ("var",), ("const", 2.0))), 0.6)
        self.assertGreaterEqual(archive.coverage(), 1)
        self.assertGreater(archive.qd_score(), 0)
        json.dumps(archive.to_dict())  # serializable


class TestNoveltyAndCascade(unittest.TestCase):
    def test_novelty_rejects_exact_duplicate(self):
        filt = qd.NoveltyFilter()
        prog = ("add", ("var",), ("const", 1.0))
        self.assertTrue(filt.is_novel(prog))
        self.assertFalse(filt.is_novel(prog))

    def test_tripwire_size(self):
        prog = ("var",)
        for _ in range(70):
            prog = ("add", prog, ("const", 1.0))
        self.assertTrue(qd.guardrail_tripwires(prog))

    def test_cascade_fidelity_tagging(self):
        task = small_task()
        rng = random.Random(3)
        weak = ("const", 100.0)
        result = qd.cascade_evaluate(weak, task.train, rng)
        self.assertIn(result["fidelity"],
                      ("rejected", "subsample", "half", "full"))
        if result["fidelity"] != "full":
            self.assertLess(result["evaluations_used"], len(task.train) * 2)
        good = ("sq", ("add", ("var",), ("const", 1.0)))
        result = qd.cascade_evaluate(good, task.train, rng)
        self.assertEqual(result["fidelity"], "full")
        self.assertAlmostEqual(result["fitness"],
                               mf.fitness(good, task.train), places=6)


class TestIslandEvolve(unittest.TestCase):
    def test_island_evolve_runs_and_measures(self):
        task = small_task()
        result = qd.island_evolve(task, mf.OperatorBandit(),
                                  random.Random(5), generations=6,
                                  islands=2, island_population=10,
                                  migration_every=3, reset_every=4)
        self.assertGreater(result["held_out_test_fitness"], 0)
        self.assertGreater(result["total_cells_across_islands"], 0)
        self.assertIn("novelty", result)


class TestGepa(unittest.TestCase):
    def test_per_instance_winners(self):
        task = small_task(1)
        candidates = [("sin", ("var",)),
                      ("add", ("sin", ("var",)), ("mul", ("const", 0.5), ("var",))),
                      ("const", 0.0)]
        winners = gr.per_instance_winners(candidates, task.train)
        self.assertTrue(winners["pool"])
        # The true-ish program should win the most instances.
        best = max(winners["wins"], key=lambda i: len(winners["wins"][i]))
        self.assertEqual(best, 1)

    def test_minibatch_gate(self):
        task = small_task()
        rng = random.Random(9)
        parent = ("const", 0.0)
        child = ("sq", ("add", ("var",), ("const", 1.0)))
        gate = gr.minibatch_gate(parent, child, task.train, rng)
        self.assertTrue(gate["accepted"])

    def test_addressed_feedback_and_frozen(self):
        task = small_task(1)
        prog = ("mul", ("const", 2.0), ("var",))
        feedback = gr.addressed_feedback(prog, task.train)
        self.assertTrue(feedback)
        reduced = gr.reduce_feedback(feedback)
        self.assertTrue(reduced)
        frozen = frozenset(fb.target_path for fb in feedback)
        child, applied = gr.apply_addressed_feedback(
            random.Random(1), prog, feedback, frozen_paths=frozen)
        self.assertIsNone(applied)

    def test_grpo_advantages(self):
        result = gr.grpo_advantages([1.0, 2.0, 3.0])
        self.assertFalse(result["discard"])
        self.assertAlmostEqual(sum(result["advantages"]), 0.0, places=3)
        self.assertTrue(gr.grpo_advantages([2.0, 2.0])["discard"])
        scaled = gr.grpo_advantages([1.0, 2.0, 3.0], scale_by_std=True)
        self.assertTrue(scaled["scaled_by_std"])

    def test_gepa_evolve_runs(self):
        task = small_task()
        result = gr.gepa_evolve(task, mf.OperatorBandit(),
                                random.Random(5), generations=5,
                                population=40)
        self.assertGreater(result["held_out_test_fitness"], 0)
        self.assertIn("gate_accepted", result["stats"])


class TestCheckpoint(unittest.TestCase):
    def test_program_serde_roundtrip_and_validation(self):
        prog = ("add", ("sin", ("var",)), ("mul", ("const", 0.5), ("var",)))
        self.assertEqual(ck.prog_from_json(ck.prog_to_json(prog)), prog)
        with self.assertRaises(ValueError):
            ck.prog_from_json(["eval", ["var"]])
        with self.assertRaises(ValueError):
            ck.prog_from_json(["const", float("inf")])
        self.assertEqual(ck.candidate_id(prog), ck.candidate_id(prog))

    def test_checkpoint_save_load_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = small_task()
            first = ck.resume_reflective(task, tmp, generations=2,
                                         population=20)
            second = ck.resume_reflective(task, tmp, generations=2,
                                          population=20)
            self.assertEqual(first["total_generations"], 2)
            self.assertEqual(second["total_generations"], 4)
            self.assertEqual(second["resumed_from_generation"], 2)
            events = ck.Checkpoint(tmp).read_events()
            kinds = [e["kind"] for e in events]
            self.assertIn("run_started", kinds)
            self.assertIn("run_resumed", kinds)

    def test_successive_halving(self):
        configs = [{"name": f"c{i}", "quality": i} for i in range(9)]
        halving = ck.SuccessiveHalving(min_resource=5,
                                       reduction_factor=3,
                                       max_resource=45)
        result = halving.run(
            configs, lambda cfg, budget: cfg["quality"] + budget / 1000)
        self.assertEqual(result["winner"]["name"], "c8")
        self.assertLess(result["budget_spent"], result["naive_budget"])

    def test_wilcoxon_prune(self):
        worse = ck.wilcoxon_prune([1.0] * 20, [0.1] * 20)
        self.assertTrue(worse["prune"])
        better = ck.wilcoxon_prune([0.1] * 20, [1.0] * 20)
        self.assertFalse(better["prune"])


class TestDaemon(unittest.TestCase):
    def test_health_and_status_endpoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            server = daemon.serve(0, tmp, evolve=False)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever,
                                      daemon=True)
            thread.start()
            try:
                with urllib.request.urlopen(
                        f"http://localhost:{port}/health",
                        timeout=5) as resp:
                    health = json.loads(resp.read())
                self.assertEqual(health["status"], "ok")
                with urllib.request.urlopen(
                        f"http://localhost:{port}/status",
                        timeout=5) as resp:
                    status = json.loads(resp.read())
                self.assertIn("claims", status)
                with urllib.request.urlopen(
                        f"http://localhost:{port}/", timeout=5) as resp:
                    page = resp.read().decode()
                self.assertIn("MetaForge is alive", page)
                self.assertNotIn("withheld", page)
            finally:
                server.shutdown()

    def test_once_mode_evolution_chunk(self):
        with tempfile.TemporaryDirectory() as tmp:
            daemon.evolution_loop(tmp, generations_per_chunk=1,
                                  pause_seconds=0, max_chunks=1)
            self.assertEqual(daemon.STATE["status"], "finished")
            self.assertTrue(
                (Path(tmp) / "quadratic_law" / "checkpoint.json").exists())


if __name__ == "__main__":
    unittest.main()


class TestNexusBridge(unittest.TestCase):
    def test_proven_claim_requires_evidence(self):
        import nexus_bridge as nb
        with self.assertRaises(ValueError):
            nb.Claim("it works", kind="proven", said_by="Wally")
        claim = nb.Claim("it works", kind="proven", said_by="Wally",
                         evidence=["report.json"])
        self.assertIn("[PROVEN]", claim.render())
        belief = nb.Claim("I believe it", kind="belief", said_by="Doug")
        self.assertIn("[BELIEF]", belief.render())

    def test_help_ledger_no_self_grading(self):
        import nexus_bridge as nb
        ledger = nb.HelpLedger()
        ledger.record_step("did a thing", self_assessment="great job me")
        self.assertEqual(ledger.summary()["awaiting_persons_word"], 1)
        ledger.person_says(0, True, quote="thank you")
        self.assertEqual(ledger.summary()["person_confirmed_helped"], 1)

    def test_shared_memory_tiers_and_supersedes(self):
        import nexus_bridge as nb
        memory = nb.SharedMemory()
        old = memory.add(nb.MemoryRecord("old fact", tier="core"))
        memory.add(nb.MemoryRecord("corrected fact", tier="core",
                                   supersedes=old.id))
        core_texts = [r.text for r in memory.core()]
        self.assertIn("corrected fact", core_texts)
        self.assertNotIn("old fact", core_texts)

    def test_constitution_check(self):
        import nexus_bridge as nb
        self.assertTrue(nb.constitution_check(
            "Please help Doug organize his evidence.")["allowed"])
        self.assertFalse(nb.constitution_check(
            "Take vengeance on them for Doug.")["allowed"])
