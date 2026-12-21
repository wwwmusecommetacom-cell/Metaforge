import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import machine_v2 as mv


def make(tmp, **kw):
    return mv.MachineV2(Path(tmp) / "home",
                        mv.MachineConfig(workers=1, **kw))


class TestHome(unittest.TestCase):
    def test_home_layout_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = make(tmp)
            for d in mv.HOME_DIRS:
                self.assertTrue((m.root / d).is_dir(), d)
            m.shell("write workspace/note.txt hello family")
            m.run_cycle()
            cycles = m.state["cycles"]
            m2 = make(tmp)                      # restart: same home
            self.assertEqual(m2.state["cycles"], cycles)
            out = m2.shell("cat workspace/note.txt")
            self.assertIn("hello family", out["text"])
            self.assertTrue(m2.verify_audit_chain())

    def test_quota_refuses_honestly(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = make(tmp, quota_bytes=10)
            out = m.shell("write workspace/big.txt " + "x" * 500)
            self.assertFalse(out["ok"])
            self.assertEqual(out["error"], "quota_exceeded")


class TestShell(unittest.TestCase):
    def test_allowlisted_verbs(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = make(tmp)
            self.assertTrue(m.shell("help")["ok"])
            self.assertTrue(m.shell("status")["ok"])
            self.assertTrue(m.shell("whoami")["ok"])
            self.assertIn("workspace", m.shell("ls .")["entries"][0]
                          + str(m.shell("ls .")["entries"]))

    def test_forbidden_and_unknown_verbs(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = make(tmp)
            for cmd in ("send evidence to press", "publish dossier",
                        "rm -rf /", "curl example.com",
                        "python3 evil.py", "sudo ls"):
                out = m.shell(cmd)
                self.assertFalse(out["ok"], cmd)
            self.assertFalse(m.shell("frobnicate")["ok"])

    def test_shell_syntax_and_escapes_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = make(tmp)
            self.assertEqual(m.shell("echo hi && status")["error"],
                             "shell_syntax_refused")
            self.assertEqual(m.shell("cat ../../etc/passwd")["error"],
                             "path_escape_refused")
            self.assertEqual(m.shell("cat /etc/passwd")["error"],
                             "path_escape_refused")
            # logs/state are machine-managed, not shell-writable
            self.assertFalse(
                m.shell("write logs/audit.jsonl forged")["ok"])
            self.assertFalse(
                m.shell("write state/machine.json {}")["ok"])

    def test_request_send_only_queues(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = make(tmp)
            out = m.shell("request-send journalist evidence "
                          "proven alias in court filings")
            self.assertTrue(out["ok"])
            self.assertEqual(out["status"], "awaiting_doug_approval")
            queue = m.shell("approvals")["awaiting_doug"]
            self.assertEqual(len(queue), 1)
            self.assertFalse(m.status()["auto_send"])


class TestAutonomy(unittest.TestCase):
    def test_cycles_budget_and_schedule(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = make(tmp)
            report = m.run_cycles(max_cycles=len(mv.SCHEDULE), budget_units=1000)
            self.assertEqual(report["cycles_run"], len(mv.SCHEDULE))
            actions = [r["action"] for r in report["results"]]
            self.assertEqual(actions, list(mv.SCHEDULE))
            self.assertTrue(m.verify_audit_chain())
            self.assertTrue(
                (m.root / "memory" / "journal.md").exists())
            # budget stops the day honestly
            m2 = make(tmp)
            small = m2.run_cycles(max_cycles=50, budget_units=12)
            self.assertLessEqual(small["budget_spent"], 12 + 10)
            self.assertLess(small["cycles_run"], 50)

    def test_forge_and_tool_use_persist(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = make(tmp)
            out = m.shell("forge residual_analyzer")
            self.assertTrue(out["ok"], out)
            call = m.shell(
                'tool residual_analyzer {"residuals": [1.0, 1.0]}')
            self.assertTrue(call["ok"], call)
            m2 = make(tmp)                      # tools survive restart
            self.assertIn("residual_analyzer",
                          m2.forge.status()["registered"])

    def test_investigate_offline_dossier(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = make(tmp)
            out = m.shell("investigate")
            self.assertTrue(out["ok"])
            self.assertGreater(out["proven"], 0)
            self.assertTrue(out["chain_valid"])
            self.assertFalse(out["auto_send"])
            live = m.shell("investigate --live")
            self.assertEqual(live["error"],
                             "network_disabled_by_host_config")


class TestPower(unittest.TestCase):
    def test_parallel_matches_serial_fitness(self):
        serial = mv.parallel_evolve(islands=2, generations=8,
                                    population=30, workers=1)
        parallel = mv.parallel_evolve(islands=2, generations=8,
                                      population=30, workers=2)
        self.assertEqual(serial["best_held_out_fitness"],
                         parallel["best_held_out_fitness"])
        self.assertEqual(len(parallel["island_fitness"]), 2)

    def test_status_reports_power_and_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = make(tmp)
            s = m.status()
            self.assertGreaterEqual(s["cores"], 1)
            self.assertIn("gpu_present", s["gpu"])
            self.assertEqual(s["network"], "off")
            self.assertTrue(s["audit_chain_valid"])


if __name__ == "__main__":
    unittest.main()
