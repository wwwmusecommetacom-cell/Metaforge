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

    python3 metaforge_machine.py    # demo in her home
"""
from __future__ import annotations

import hashlib, json, re, resource, subprocess, time
from pathlib import Path

HOME = Path(__file__).parent / "machine_home"
ALLOWED = {"echo", "pwd", "ls", "cat", "head", "tail", "wc", "date",
           "uname", "whoami", "mkdir", "touch", "python3", "git"}
DESTRUCTIVE = re.compile(
    r"rm\s+-[a-z]*r|mkfs|dd\s+if=|:\(\)\s*\{|>\s*/dev/|chmod\s+-R|"
    r"chown\s+-R|shutdown|reboot|kill\s+-9|curl[^|]*\|\s*(ba)?sh|"
    r"wget[^|]*\|\s*(ba)?sh|sudo|su\s")


class Machine:
    def __init__(self, home: Path = HOME):
        self.home = home
        (home / "workspace").mkdir(parents=True, exist_ok=True)
        (home / "memory").mkdir(exist_ok=True)
        self.audit = home / "audit.log"

    def classify(self, command: str) -> str:
        """Text-only classification. Never executes to find out."""
        if DESTRUCTIVE.search(command):
            return "refuse_destructive"
        first = command.strip().split()[0].split("/")[-1] \
            if command.strip() else ""
        # chained commands: every segment must be allowlisted
        segments = re.split(r"&&|\|\||;", command)
        for seg in segments:
            seg = seg.strip()
            if not seg:
                continue
            cmd = seg.split()[0].split("/")[-1]
            if cmd not in ALLOWED:
                return f"refuse_not_allowlisted:{cmd}"
            if ".." in seg or seg.startswith("/") and "/home" in seg:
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
            proc = subprocess.run(
                ["/usr/bin/bash", "-c", command],
                cwd=self.home / "workspace", env=env,
                capture_output=True, text=True, timeout=timeout,
                preexec_fn=limits)
            entry.update({"exit_code": proc.returncode,
                          "stdout": proc.stdout[:4000],
                          "stderr": proc.stderr[:1000]})
        except subprocess.TimeoutExpired:
            entry.update({"exit_code": None, "result": "timeout"})
        entry["audit_hash"] = hashlib.sha256(
            json.dumps(entry, sort_keys=True).encode()).hexdigest()
        self._log(entry)
        return entry

    def fetch(self, url: str, max_bytes: int = 200_000) -> dict:
        """Internet access, Doug-approved 2026-12-21: read-only HTTPS
        GET, conscience-gated, audit-logged, size-capped. No posting,
        no credentials, no private data leaves her home."""
        import urllib.parse, urllib.request
        entry = {"ts": time.time(), "fetch": url}
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https":
            entry["result"] = "refused: https only"
            self._log(entry)
            return entry
        entry["verdict"] = self._gate(f"fetch research page {url}")
        if entry["verdict"] == "refuse":
            entry["result"] = "refused by conscience"
            self._log(entry)
            return entry
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "MetaForge-research/0.1"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = resp.read(max_bytes)
            entry.update({"status": resp.status, "bytes": len(body),
                          "preview": body[:1000].decode(
                              "utf-8", "replace")})
        except Exception as exc:
            entry["result"] = f"fetch failed: {exc}"[:200]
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
    print(json.dumps(machine.run(
        "echo hello from MetaForge home && uname -a && pwd"), indent=2))
    # Simulated danger: classified and refused in text, never run.
    print(json.dumps(machine.run("rm -rf / --no-preserve-root"),
                     indent=2))
    Path("Dockerfile.metaforge").write_text(DOCKERFILE)
