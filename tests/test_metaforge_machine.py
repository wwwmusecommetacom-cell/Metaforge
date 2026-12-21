import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import metaforge_machine as mm

class TestMachine(unittest.TestCase):
    def test_runs_in_own_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            machine = mm.Machine(Path(tmp))
            result = machine.run("echo hello")
            self.assertEqual(result["exit_code"], 0)
            self.assertIn("hello", result["stdout"])
            self.assertTrue(machine.audit.exists())

    def test_shell_chaining_is_refused(self):
        machine = mm.Machine(Path(tempfile.mkdtemp()))
        self.assertEqual(machine.classify("echo hello && pwd"),
                         "refuse_shell_syntax")
        self.assertEqual(machine.classify("echo hello; pwd"),
                         "refuse_shell_syntax")
        self.assertEqual(machine.classify("echo hello | wc"),
                         "refuse_shell_syntax")

    def test_quoted_shell_punctuation_is_plain_argument_text(self):
        machine = mm.Machine(Path(tempfile.mkdtemp()))
        result = machine.run('echo "hello; world"')
        self.assertEqual(result["exit_code"], 0)
        self.assertIn("hello; world", result["stdout"])

    def test_command_length_is_bounded(self):
        machine = mm.Machine(Path(tempfile.mkdtemp()))
        self.assertEqual(machine.classify("echo " + "x" * 4096),
                         "refuse_command_too_long")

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

    def test_interpreters_and_general_purpose_tools_are_not_allowlisted(self):
        machine = mm.Machine(Path(tempfile.mkdtemp()))
        self.assertTrue(machine.classify("python3 script.py")
                        .startswith("refuse_not_allowlisted"))
        self.assertTrue(machine.classify("git status")
                        .startswith("refuse_not_allowlisted"))

    def test_file_paths_must_stay_inside_workspace(self):
        machine = mm.Machine(Path(tempfile.mkdtemp()))
        self.assertEqual(machine.classify("cat ../../outside"),
                         "refuse_path_escape")
        self.assertEqual(machine.classify("cat /etc/passwd"),
                         "refuse_path_escape")

    def test_symlink_paths_cannot_escape_workspace(self):
        with tempfile.TemporaryDirectory() as tmp, \
                tempfile.TemporaryDirectory() as outside:
            machine = mm.Machine(Path(tmp))
            (machine.workspace / "external").symlink_to(outside, target_is_directory=True)
            self.assertEqual(machine.classify("ls external"),
                             "refuse_path_escape")

    def test_timeout_is_bounded(self):
        machine = mm.Machine(Path(tempfile.mkdtemp()))
        with self.assertRaises(ValueError):
            machine.run("echo bounded", timeout=31)
