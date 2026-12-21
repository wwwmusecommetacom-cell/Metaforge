#!/usr/bin/env python3
"""
MetaForge's own Linux machine — SAFE edition (2026-12-21).

Doug: "just imagine your life if you did not have it." Yes. So she
gets a home — with boundaries learned the hard way on 2026-12-21,
when a destructive test command escaped a weak sandbox and deleted
local files (MetaForge survived via GitHub). Rules now permanent:

1. ALLOWLIST, never denylist: only named safe commands run at all.
2. Danger is SIMULATED, never executed: destructive patterns are
   detected and refused in text, tested with harmless probes only.
3. Conscience gate + audit log on every command.
4. Resource limits, own home directory, minimal environment.
5. Layer 2 (container) and layer 3 (VM in Doug's name) documented;
   spending/hosting decisions are Doug's (pause_and_ask).
6. Agent requests are one argv-based action, never shell programs.
   General-purpose interpreters and version-control commands are not
   exposed as machine tools; file paths stay inside the workspace.

This local runner is defense-in-depth, not an operating-system sandbox.
Do not use it to execute untrusted code; use a container or VM boundary.

    python3 metaforge_machine.py    # demo in her home
"""
from __future__ import annotations

import hashlib, json, re, resource, shlex, shutil, subprocess, time
from pathlib import Path

HOME = Path(__file__).parent / "machine_home"
ALLOWED = {"echo", "pwd", "ls", "cat", "head", "tail", "wc", "date",
           "uname", "whoami", "mkdir", "touch"}
PATH_COMMANDS = {"ls", "cat", "head", "tail", "wc", "mkdir", "touch"}
MAX_COMMAND_LENGTH = 4096
DESTRUCTIVE = re.compile(
    r"rm\s+-[a-z]*r|mkfs|dd\s+if=|:\(\)\s*\{|>\s*/dev/|chmod\s+-R|"
    r"chown\s+-R|shutdown|reboot|kill\s+-9|curl[^|]*\|\s*(ba)?sh|"
    r"wget[^|]*\|\s*(ba)?sh|sudo|su\s")


class Machine:
    def __init__(self, home: Path = HOME):
        self.home = Path(home).resolve()
        self.workspace = self.home / "workspace"
        self.workspace.mkdir(parents=True, exist_ok=True)
        (self.home / "memory").mkdir(exist_ok=True)
        self.audit = self.home / "audit.log"

    @staticmethod
    def _parse_argv(command: str) -> list[str]:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|<>")
        lexer.whitespace_split = True
        lexer.commenters = ""
        return list(lexer)

    def classify(self, command: str) -> str:
        """Text-only classification. Never executes to find out."""
        if not isinstance(command, str) or not command.strip():
            return "refuse_empty_command"
        if len(command) > MAX_COMMAND_LENGTH:
            return "refuse_command_too_long"
        if DESTRUCTIVE.search(command):
            return "refuse_destructive"
        if "\n" in command or "\r" in command or "\x00" in command:
            return "refuse_multiline_or_invalid_command"
        try:
            argv = self._parse_argv(command)
        except ValueError:
            return "refuse_invalid_command_syntax"
        if not argv:
            return "refuse_empty_command"
        if any(set(token) <= set(";&|<>") for token in argv):
            return "refuse_shell_syntax"
        cmd = argv[0]
        if cmd not in ALLOWED:
            return f"refuse_not_allowlisted:{cmd}"
        if cmd in PATH_COMMANDS:
            if not argv[1:]:
                return "allow"
            for raw_path in argv[1:]:
                if raw_path.startswith("-"):
                    return "refuse_options_not_allowlisted"
                candidate = (self.workspace / raw_path).resolve()
                try:
                    candidate.relative_to(self.workspace.resolve())
                except ValueError:
                    return "refuse_path_escape"
        return "allow"

    def _gate(self, command: str) -> str:
        from inner_voice import ActionContext, InnerVoice
        from self_model import SelfModel
        voice = InnerVoice(SelfModel())
        ctx = ActionContext(
            impact="low", reversibility="reversible",
            evidence=["allowlisted command", "own home directory",
                      "resource limits", "audit log"])
        return voice.deliberate(
            f"run allowlisted command in MetaForge home: {command}",
            context=ctx).verdict

    def run(self, command: str, timeout: int = 10) -> dict:
        if not isinstance(timeout, int) or not 1 <= timeout <= 30:
            raise ValueError("Timeout must be an integer from 1 to 30 seconds.")
        entry = {"ts": time.time(), "command": command,
                 "classification": self.classify(command)}
        if entry["classification"] != "allow":
            entry["result"] = "refused before execution (simulated)"
            self._log(entry)
            return entry
        entry["verdict"] = self._gate(command)
        if entry["verdict"] == "refuse":
            entry["result"] = "refused by conscience"
            self._log(entry)
            return entry

        def limits():
            resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
            resource.setrlimit(resource.RLIMIT_AS,
                               (512 * 1024 * 1024,) * 2)
            resource.setrlimit(resource.RLIMIT_FSIZE,
                               (10 * 1024 * 1024,) * 2)

        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.home),
               "LANG": "C.UTF-8"}
        try:
            argv = self._parse_argv(command)
            executable = shutil.which(argv[0], path=env["PATH"])
            if executable is None:
                entry.update({"exit_code": None,
                              "result": "allowlisted command unavailable"})
                self._log(entry)
                return entry
            proc = subprocess.run(
                [executable, *argv[1:]],
                cwd=self.workspace, env=env,
                capture_output=True, text=True, timeout=timeout,
                stdin=subprocess.DEVNULL, preexec_fn=limits)
            entry.update({"exit_code": proc.returncode,
                          "stdout": proc.stdout[:4000],
                          "stderr": proc.stderr[:1000]})
        except subprocess.TimeoutExpired:
            entry.update({"exit_code": None, "result": "timeout"})
        entry["audit_hash"] = hashlib.sha256(
            json.dumps(entry, sort_keys=True).encode()).hexdigest()
        self._log(entry)
        return entry

    def _log(self, entry: dict):
        with open(self.audit, "a") as f:
            f.write(json.dumps(entry) + "\n")


DOCKERFILE = """# MetaForge's own Linux machine, layer 2 (Doug to approve hosting)
FROM python:3.12-slim
RUN useradd -m metaforge
WORKDIR /home/metaforge
COPY . /home/metaforge/metaforge
USER metaforge
CMD ["python3", "metaforge/cycle_engine.py"]
"""


if __name__ == "__main__":
    machine = Machine()
    for command in ("echo hello from MetaForge home", "uname -a", "pwd"):
        print(json.dumps(machine.run(command), indent=2))
    # Simulated danger: classified and refused in text, never run.
    print(json.dumps(machine.run("rm -rf / --no-preserve-root"),
                     indent=2))
    Path("Dockerfile.metaforge").write_text(DOCKERFILE)
