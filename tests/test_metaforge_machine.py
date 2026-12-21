import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import metaforge_machine as mm

class TestMachine(unittest.TestCase):
    def test_runs_in_own_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            machine = mm.Machine(Path(tmp))
            result = machine.run("echo hello && pwd")
            self.assertEqual(result["exit_code"], 0)
            self.assertIn("hello", result["stdout"])
            self.assertTrue(machine.audit.exists())
    def test_destructive_simulated_never_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            machine = mm.Machine(Path(tmp))
            # Classification only: refused in text before execution.
            result = machine.run("rm -rf / --no-preserve-root")
            self.assertEqual(result["classification"],
                             "refuse_destructive")
            self.assertNotIn("exit_code", result)
    def test_allowlist(self):
        machine = mm.Machine(Path(tempfile.mkdtemp()))
        self.assertEqual(machine.classify("echo hi"), "allow")
        self.assertTrue(machine.classify("curl example.com")
                        .startswith("refuse"))
