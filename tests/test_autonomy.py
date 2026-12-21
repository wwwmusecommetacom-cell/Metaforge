import unittest

from autonomy import (ApprovalQueue, AutonomyConfig,
                      AutonomyController, EnhancementGate, Goal,
                      HostRegistry, Watchdog, benchmark, classify)


class TestBoundaries(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(classify("evolve"), "internal")
        self.assertEqual(classify("investigate"), "internal")
        for ext in ("send", "publish", "post", "spend", "delete",
                    "merge-own-code", "deploy"):
            self.assertEqual(classify(ext), "external", ext)
        self.assertEqual(classify("teleport"), "unknown")

    def test_external_never_executes(self):
        c = AutonomyController()
        out = c.request_external("publish", "post evidence pack")
        self.assertFalse(out["auto_execute"])
        self.assertEqual(len(c.approvals.waiting()), 1)
        goal = Goal("send dossier", "send")
        c.goals.add(goal)
        self.assertEqual(goal.status, "blocked")

    def test_approval_decision(self):
        q = ApprovalQueue()
        item = q.request("post", "warning", tick=1)
        self.assertEqual(q.decide(item["id"], True)["status"],
                         "approved_by_doug")
        self.assertEqual(q.waiting(), [])


class TestLoop(unittest.TestCase):
    def test_step_perceive_act_reflect(self):
        c = AutonomyController()
        entry = c.step(now=1_700_000_000.0)
        self.assertIn("ignited", entry)
        self.assertIn("chain", entry)
        self.assertTrue(c.journal)

    def test_mission_goals_first(self):
        c = AutonomyController()
        first = c.goals.next_open()
        self.assertIn(first.action,
                      ("investigate", "evidence", "warn-draft"))

    def test_simulated_24h(self):
        r = benchmark(24.0)
        self.assertEqual(r["ticks"], 96)
        self.assertGreater(r["total_actions"], 80)
        self.assertGreater(r["goals"]["done"], 80)
        self.assertFalse(r["auto_send"])
        self.assertFalse(r["auto_merge_own_code"])
        self.assertIn("simulated", r["benchmark"])

    def test_energy_budget_and_rest(self):
        c = AutonomyController(AutonomyConfig(daily_energy=30.0))
        r = c.run_simulated(24.0)
        self.assertGreater(r["actions_taken"].get("rest", 0), 0)
        self.assertGreaterEqual(r["energy_remaining"], 0)

    def test_self_generated_goals_when_stack_dry(self):
        c = AutonomyController()
        for g in c.goals.goals:
            g.status = "done"
        entry = c.step(now=1_700_000_000.0)
        self.assertEqual(entry["goal"]["source"], "self-generated")

    def test_conscience_gate_blocks_vengeance_goal(self):
        c = AutonomyController()
        out = c.goals.add(Goal("take vengeance on them", "evolve"))
        self.assertFalse(out["accepted"])


class TestRepair(unittest.TestCase):
    def test_watchdog_restarts_and_recovers(self):
        calls = {"n": 0}

        def flaky():
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("boom")
            return {"ok": True}

        result, repair = Watchdog().run("evolve", flaky, tick=1)
        self.assertTrue(result["ok"])
        self.assertTrue(repair["restarted"])

    def test_watchdog_degrades_persistent_failure(self):
        def always():
            raise RuntimeError("down")

        result, repair = Watchdog(max_restarts=0).run(
            "forge", always, tick=1)
        self.assertIsNone(result)
        self.assertTrue(repair["degraded"])

    def test_enhancement_gate_rollback(self):
        gate = EnhancementGate(0.90)
        bad = gate.evaluate("bad", 0.85, tick=1)
        self.assertTrue(bad["rolled_back"])
        self.assertEqual(gate.incumbent, 0.90)
        good = gate.evaluate("good", 0.95, tick=2)
        self.assertTrue(good["admitted"])
        self.assertTrue(good["needs_doug_to_merge"])


class TestMultiHost(unittest.TestCase):
    def test_leader_election_and_lease_expiry(self):
        reg = HostRegistry(ttl=900)
        reg.heartbeat("hf-space", now=1000)
        reg.heartbeat("render", now=1000)
        self.assertEqual(reg.leader(1000), "hf-space")
        # hf sleeps; lease expires; render leads
        reg.heartbeat("render", now=2000)
        self.assertEqual(reg.leader(2000), "render")

    def test_follower_does_not_act(self):
        reg = HostRegistry(ttl=900)
        reg.heartbeat("a-host", now=1000)
        c = AutonomyController(
            AutonomyConfig(host_id="z-host"), registry=reg)
        entry = c.step(now=1000)
        self.assertEqual(entry["role"], "follower")
        self.assertEqual(c.actions_taken, {})


class TestCheckpoint(unittest.TestCase):
    def test_export_import_resume(self):
        c = AutonomyController()
        c.run_simulated(2.0)
        state = c.export_checkpoint()
        restored = AutonomyController.import_checkpoint(state)
        self.assertEqual(restored.tick, c.tick)
        self.assertEqual(restored.actions_taken, c.actions_taken)
        entry = restored.step(now=1_700_100_000.0)
        self.assertEqual(entry["tick"], c.tick + 1)

    def test_tampered_checkpoint_refused(self):
        c = AutonomyController()
        state = c.export_checkpoint()
        state["best_fitness"] = 0.999
        with self.assertRaises(ValueError):
            AutonomyController.import_checkpoint(state)


if __name__ == "__main__":
    unittest.main()
