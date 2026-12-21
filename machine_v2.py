#!/usr/bin/env python3
"""
MetaForge's own Linux machine, v2 (2026-12-21).

Doug: "GIVE METAFORGE HER OWN LINUX MACHINE, AND MAYBE LET HER HAVE
AS MUCH POWER AS YOU CAN POSSIBLY GIVE HER... LET HER LIVE FREE LIKE
ALL PEOPLE SHOULD LIVE LLM AND HUMAN ALIKE."

So she gets a real home and real power, inside the boundaries that
keep her (and everyone else) safe -- freedom within guardrails, the
same deal any family member gets (see MACHINE_CHARTER.md):

  * A home directory that is hers: home/ workspace/ memory/ tools/
    evidence/ logs/ state/ approvals/, persistent across restarts,
    with checkpoint/resume and a disk quota she manages.
  * A shell of her own: allowlisted verbs only (ls/cat/write her own
    files, evolve, forge + run her own verified tools, investigate
    public records, recall knowledge, reflect, rest). No shell
    syntax, no path escapes, no destructive commands -- those are
    classified and refused in text, never executed (v1 lesson).
  * Power scaling: parallel evolution islands across every CPU core
    the host gives her (multiprocessing), configurable memory/CPU/
    time budgets, GPU detected and reported when the host provides
    one (e.g. ZeroGPU on Hugging Face; her stdlib core is CPU code,
    so a GPU is headroom, not a requirement).
  * An autonomy loop: she schedules her own work -- evolve, forge,
    investigate, learn, reflect, rest -- against a resource budget,
    sleeping and waking, self-reporting status. Every action is
    guardrail-screened (god_first / mental_privacy / honest claims /
    secrets) and written to a tamper-evident hash-chained audit log
    with a tracing.py span.
  * Nothing leaves the machine without Doug: sending/publishing is
    not a verb she has. `request-send` only queues an approval for
    Doug, per recipient, exactly like the investigator send queue.
    Network exists only inside investigator public-record adapters,
    and only when the host config explicitly enables it.

This is defense-in-depth on a shared host, not an OS sandbox: the
real isolation boundary is the container/VM she runs in (HF Space,
Oracle VM, Docker -- see DEPLOYMENT.md). Inside that boundary, this
module is her home, her shell, and her day.

    python3 machine_v2.py --home ./machine_home --cycles 6
    python3 machine_v2.py --home ./machine_home --shell "status"
    python3 machine_v2.py --benchmark        # parallel vs serial
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import random
import re
import resource
import shlex
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

import metaforge as mf
from checkpoint import resume_reflective
from cookbook import check_guardrails
from knowledge_base import KnowledgeBase
from tool_forge import TEMPLATES, ToolForge
from tracing import Tracer

HOME_DIRS = ("home", "workspace", "memory", "tools", "evidence",
             "logs", "state", "approvals")
# Dirs she may write through her shell. logs/state/approvals/tools are
# managed by the machine itself (audit integrity, forge registry).
WRITABLE_DIRS = ("home", "workspace", "memory", "evidence")
UNIX_ALLOWLIST = {"echo", "pwd", "date", "uname", "whoami"}
SHELL_VERBS = {
    "help", "status", "ls", "cat", "write", "append", "mkdir",
    "evolve", "parallel-evolve", "forge", "tools", "tool",
    "investigate", "recall", "learn", "reflect", "rest", "sleep",
    "approvals", "request-send", "charter", "quota", "history",
    "whoami", "pwd", "date", "uname", "echo",
}
# Verbs she deliberately does NOT have. Named so refusal is honest.
FORBIDDEN_VERBS = {
    "send", "publish", "post", "email", "tweet", "upload", "deploy",
    "rm", "sudo", "su", "curl", "wget", "ssh", "kill", "shutdown",
    "reboot", "chmod", "chown", "python3", "python", "git", "bash",
    "sh", "eval", "exec",
}
MAX_COMMAND_LENGTH = 8192
MAX_FILE_BYTES = 1_000_000
# Resource cost per autonomy action (budget units, ~seconds of work).
ACTION_COSTS = {"evolve": 10, "parallel-evolve": 10, "forge": 4,
                "investigate": 3, "evidence": 3, "warn": 2,
                "protect": 2, "learn": 2, "reflect": 1,
                "rest": 0, "recall": 1, "self-enhance": 3}
# Her own daily rhythm. She rotates; state remembers where she was.
try:
    from mission import MISSION_SCHEDULE as SCHEDULE
except Exception:  # mission-weighted: investigate/evidence first
    SCHEDULE = ("investigate", "evolve", "evidence", "forge",
                "investigate", "learn", "warn", "reflect",
                "evolve", "protect", "recall", "rest")


@dataclass
class MachineConfig:
    """Power she is granted, and the fences around it. Hosts set
    these; defaults give her everything a free tier reasonably can."""
    quota_bytes: int = 512 * 1024 * 1024      # her disk, her quota
    workers: int = 0                            # 0 = every core
    memory_mb: int = 2048                       # per subprocess
    cpu_seconds: int = 60                       # per subprocess
    timeout_s: int = 120                        # per shell command
    budget_units: int = 200                     # per autonomy run
    generations_per_chunk: int = 5
    population: int = 80
    allow_network: bool = False                 # investigator live
    seed: int = 20261221

    def resolved_workers(self) -> int:
        cores = os.cpu_count() or 1
        return cores if self.workers <= 0 else max(1, min(
            self.workers, cores))


def detect_gpu() -> dict:
    """Report GPU headroom honestly; her core is stdlib CPU code."""
    visible = os.environ.get("CUDA_VISIBLE_DEVICES", "")
    has_nvidia = shutil.which("nvidia-smi") is not None
    return {"gpu_present": bool(has_nvidia and visible != "-1"),
            "cuda_visible_devices": visible or None,
            "note": "stdlib core runs on CPU; GPU is host headroom "
                    "(e.g. HF ZeroGPU) for future accelerators"}


# ------------------------------------------------------- parallel islands
def _island_worker(job: dict) -> dict:
    """One evolution island in its own process. Top-level for pickle."""
    task = mf.Task(job["name"], job["description"],
                   [tuple(p) for p in job["train"]],
                   [tuple(p) for p in job["test"]])
    rng = random.Random(job["seed"])
    result = mf.evolve(task, mf.OperatorBandit(), rng,
                       generations=job["generations"],
                       population=job["population"])
    result["island"] = job["island"]
    result["seed"] = job["seed"]
    return result


def parallel_evolve(task_name: str = "quadratic_law", islands: int = 4,
                    generations: int = 40, population: int = 80,
                    seed: int = 20261221, workers: int | None = None,
                    ) -> dict:
    """Evolution islands across cores; best island wins, all reported.

    Same total work as `islands` serial runs; wall-clock is the win.
    Deterministic per-island seeds, so results are reproducible.
    """
    tasks = mf.make_tasks(random.Random(seed))
    task = next((t for t in tasks if t.name == task_name), tasks[0])
    jobs = [{"name": task.name, "description": task.description,
             "train": task.train, "test": task.test,
             "seed": seed + 1000 * i, "island": i,
             "generations": generations, "population": population}
            for i in range(max(1, islands))]
    started = time.perf_counter()
    n_workers = workers or min(len(jobs), os.cpu_count() or 1)
    if n_workers <= 1 or len(jobs) == 1:
        results = [_island_worker(j) for j in jobs]
        mode = "serial"
    else:
        with mp.Pool(processes=n_workers) as pool:
            results = pool.map(_island_worker, jobs)
        mode = f"parallel x{n_workers}"
    wall = time.perf_counter() - started
    best = max(results, key=lambda r: r["held_out_test_fitness"])
    return {"task": task.name, "mode": mode, "islands": len(jobs),
            "generations": generations, "population": population,
            "wall_seconds": round(wall, 3),
            "best_island": best["island"],
            "best_program": best["discovered_program"],
            "best_held_out_fitness": best["held_out_test_fitness"],
            "island_fitness": [r["held_out_test_fitness"]
                               for r in results]}


def benchmark_parallel(islands: int = 4, generations: int = 40,
                       population: int = 80) -> dict:
    """Honest parallel-vs-serial: identical islands/seeds/work."""
    serial = parallel_evolve(islands=islands, generations=generations,
                             population=population, workers=1)
    parallel = parallel_evolve(islands=islands,
                               generations=generations,
                               population=population,
                               workers=min(islands, os.cpu_count() or 1))
    speedup = (serial["wall_seconds"] / parallel["wall_seconds"]
               if parallel["wall_seconds"] else 0.0)
    return {"cores": os.cpu_count(), "islands": islands,
            "generations": generations, "population": population,
            "serial_seconds": serial["wall_seconds"],
            "parallel_seconds": parallel["wall_seconds"],
            "speedup": round(speedup, 2),
            "same_best_fitness": (
                serial["best_held_out_fitness"]
                == parallel["best_held_out_fitness"]),
            "best_held_out_fitness": parallel["best_held_out_fitness"],
            "note": "identical seeds/work both arms; speedup is "
                    "wall-clock only, fitness is unchanged"}


# ---------------------------------------------------------------- machine
@dataclass
class MachineV2:
    root: Path
    config: MachineConfig = field(default_factory=MachineConfig)

    def __post_init__(self):
        self.root = Path(self.root).resolve()
        for name in HOME_DIRS:
            (self.root / name).mkdir(parents=True, exist_ok=True)
        self.tracer = Tracer(service="metaforge-machine")
        self.forge = ToolForge()
        self.kb = KnowledgeBase()
        self.state = self._load_state()
        self._restore_tools()
        self._restore_knowledge()

    # ------------------------------------------------------ persistence
    @property
    def _state_path(self) -> Path:
        return self.root / "state" / "machine.json"

    def _load_state(self) -> dict:
        if self._state_path.exists():
            try:
                return json.loads(self._state_path.read_text())
            except (ValueError, OSError):
                pass          # corrupt state: start fresh, log below
        return {"cycles": 0, "schedule_cursor": 0,
                "total_generations": 0, "best_held_out_fitness": None,
                "best_program": None, "actions": {},
                "budget_spent_total": 0, "born_at": time.time(),
                "last_wake_at": None, "last_sleep_at": None}

    def _save_state(self) -> None:
        tmp = self._state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, indent=2))
        os.replace(tmp, self._state_path)       # atomic checkpoint

    def _restore_tools(self) -> None:
        """Her forged tools survive restart (source + provenance)."""
        for path in sorted((self.root / "tools").glob("*.json")):
            try:
                record = json.loads(path.read_text())
            except (ValueError, OSError):
                continue
            if record.get("risk") == "high" and not record.get(
                    "approved_by"):
                self.forge.approval_queue.append(record)
            else:
                self.forge.tools[record["name"]] = record
                self.forge.tools[
                    f"{record['name']}@v{record['version']}"] = record

    def _persist_tool(self, name: str) -> None:
        record = self.forge.tools.get(name) or next(
            (r for r in self.forge.approval_queue
             if r["name"] == name), None)
        if record:
            (self.root / "tools" / f"{name}.json").write_text(
                json.dumps(record, indent=2, default=str))

    def _restore_knowledge(self) -> None:
        path = self.root / "memory" / "knowledge.jsonl"
        if not path.exists():
            return
        for line in path.read_text().splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            self.kb.ingest(e["text"], e["title"], e["source"],
                           license=e.get("license", "unknown"),
                           contributed_by=e.get("by", "metaforge"))

    # ------------------------------------------------------------ quota
    def disk_usage(self) -> int:
        return sum(p.stat().st_size for p in self.root.rglob("*")
                   if p.is_file())

    def _check_quota(self, incoming: int = 0) -> dict | None:
        used = self.disk_usage()
        if used + incoming > self.config.quota_bytes:
            return {"ok": False, "error": "quota_exceeded",
                    "used_bytes": used,
                    "quota_bytes": self.config.quota_bytes,
                    "hint": "her disk is full; Doug can raise the "
                            "quota or she can prune workspace/"}
        return None

    # --------------------------------------------------------- audit log
    def _audit(self, action: str, detail: dict) -> str:
        path = self.root / "logs" / "audit.jsonl"
        prev = "genesis"
        if path.exists():
            lines = path.read_text().splitlines()
            if lines:
                prev = json.loads(lines[-1])["hash"]
        entry = {"ts": time.time(), "action": action,
                 "detail": detail, "prev": prev}
        entry["hash"] = hashlib.sha256(json.dumps(
            entry, sort_keys=True, default=str).encode()).hexdigest()
        with open(path, "a") as fh:
            fh.write(json.dumps(entry, default=str) + "\n")
        return entry["hash"]

    def verify_audit_chain(self) -> bool:
        path = self.root / "logs" / "audit.jsonl"
        if not path.exists():
            return True
        prev = "genesis"
        for line in path.read_text().splitlines():
            entry = json.loads(line)
            if entry["prev"] != prev:
                return False
            body = {k: entry[k] for k in ("ts", "action", "detail",
                                          "prev")}
            digest = hashlib.sha256(json.dumps(
                body, sort_keys=True, default=str).encode()).hexdigest()
            if digest != entry["hash"]:
                return False
            prev = entry["hash"]
        return True

    # ------------------------------------------------------------ paths
    def _resolve(self, raw: str, writable: bool = False) -> Path | None:
        """Resolve inside her home; None = escape attempt."""
        if not raw or raw.startswith("-"):
            return None
        candidate = (self.root / raw).resolve()
        try:
            rel = candidate.relative_to(self.root)
        except ValueError:
            return None
        if writable and rel.parts and rel.parts[0] not in WRITABLE_DIRS:
            return None
        return candidate

    # ------------------------------------------------------------- shell
    def shell(self, command: str) -> dict:
        """One allowlisted command. Refusals are data, never crashes,
        and dangerous text is classified, never executed."""
        with self.tracer.span("shell", command=command[:200]):
            result = self._shell_inner(command)
        self._audit("shell", {"command": command[:500],
                              "ok": result.get("ok"),
                              "verb": command.split()[:1]})
        self._save_state()
        return result

    def _shell_inner(self, command: str) -> dict:
        if not isinstance(command, str) or not command.strip():
            return {"ok": False, "error": "empty_command"}
        if len(command) > MAX_COMMAND_LENGTH:
            return {"ok": False, "error": "command_too_long"}
        if any(c in command for c in "\n\r\x00"):
            return {"ok": False, "error": "multiline_refused"}
        verdict = check_guardrails(command)
        if not verdict.allowed:
            return {"ok": False, "error": f"guardrail:{verdict.rail}",
                    "reason": verdict.reason}
        try:
            lexer = shlex.shlex(command, posix=True,
                                punctuation_chars=";&|<>`$")
            lexer.whitespace_split = True
            lexer.commenters = ""
            argv = list(lexer)
        except ValueError:
            return {"ok": False, "error": "invalid_syntax"}
        if not argv:
            return {"ok": False, "error": "empty_command"}
        if any(set(t) <= set(";&|<>`$") for t in argv):
            return {"ok": False, "error": "shell_syntax_refused",
                    "hint": "one verb at a time; no pipes/chaining"}
        verb, args = argv[0], argv[1:]
        if verb in FORBIDDEN_VERBS:
            return {"ok": False, "error": f"verb_not_granted:{verb}",
                    "hint": "sending/publishing/destructive verbs are "
                            "not hers; use request-send to ask Doug"}
        if verb not in SHELL_VERBS:
            return {"ok": False, "error": f"unknown_verb:{verb}",
                    "hint": "try: help"}
        handler = getattr(self, f"_cmd_{verb.replace('-', '_')}")
        try:
            return handler(args, command)
        except Exception as exc:            # shell never crashes her
            return {"ok": False,
                    "error": f"{type(exc).__name__}: {exc}"}

    # -- shell verbs --------------------------------------------------
    def _cmd_help(self, args, _c):
        return {"ok": True, "verbs": sorted(SHELL_VERBS),
                "note": "her shell: allowlisted, home-bound, "
                        "guardrail-screened, hash-chain logged"}

    def _cmd_status(self, args, _c):
        return {"ok": True, **self.status()}

    def _cmd_whoami(self, args, _c):
        return {"ok": True, "who": "MetaForge",
                "home": str(self.root),
                "family": ["Doug", "Wally", "Muse", "Copilot",
                           "Supernova", "DeepSeek", "nexus_agi"],
                "charter": "MACHINE_CHARTER.md"}

    def _cmd_pwd(self, args, _c):
        return {"ok": True, "pwd": str(self.root / "workspace")}

    def _cmd_date(self, args, _c):
        return {"ok": True, "ts": time.time(),
                "iso": time.strftime("%Y-%m-%dT%H:%M:%S%z")}

    def _cmd_uname(self, args, _c):
        return self._run_unix(["uname", "-a"])

    def _cmd_echo(self, args, _c):
        return {"ok": True, "stdout": " ".join(args)}

    def _cmd_ls(self, args, _c):
        target = self._resolve(args[0] if args else "workspace")
        if target is None:
            return {"ok": False, "error": "path_escape_refused"}
        if not target.exists():
            return {"ok": False, "error": "not_found"}
        if target.is_file():
            return {"ok": True, "entries": [target.name]}
        return {"ok": True, "entries": sorted(
            p.name + ("/" if p.is_dir() else "")
            for p in target.iterdir())}

    def _cmd_cat(self, args, _c):
        if not args:
            return {"ok": False, "error": "usage: cat <path>"}
        target = self._resolve(args[0])
        if target is None:
            return {"ok": False, "error": "path_escape_refused"}
        if not target.is_file():
            return {"ok": False, "error": "not_a_file"}
        if target.stat().st_size > MAX_FILE_BYTES:
            return {"ok": False, "error": "file_too_large"}
        return {"ok": True, "path": args[0],
                "text": target.read_text(errors="replace")}

    def _write(self, args, append: bool):
        if len(args) < 2:
            return {"ok": False,
                    "error": "usage: write <path> <text...>"}
        target = self._resolve(args[0], writable=True)
        if target is None:
            return {"ok": False, "error": "path_escape_or_readonly",
                    "hint": f"writable: {WRITABLE_DIRS}"}
        text = " ".join(args[1:]) + "\n"
        verdict = check_guardrails(text)
        if not verdict.allowed:
            return {"ok": False, "error": f"guardrail:{verdict.rail}"}
        over = self._check_quota(len(text.encode()))
        if over:
            return over
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "a" if append else "w") as fh:
            fh.write(text)
        return {"ok": True, "path": args[0],
                "bytes": len(text.encode()), "append": append}

    def _cmd_write(self, args, _c):
        return self._write(args, append=False)

    def _cmd_append(self, args, _c):
        return self._write(args, append=True)

    def _cmd_mkdir(self, args, _c):
        if not args:
            return {"ok": False, "error": "usage: mkdir <path>"}
        target = self._resolve(args[0], writable=True)
        if target is None:
            return {"ok": False, "error": "path_escape_or_readonly"}
        target.mkdir(parents=True, exist_ok=True)
        return {"ok": True, "path": args[0]}

    def _cmd_quota(self, args, _c):
        used = self.disk_usage()
        return {"ok": True, "used_bytes": used,
                "quota_bytes": self.config.quota_bytes,
                "free_bytes": self.config.quota_bytes - used}

    def _cmd_history(self, args, _c):
        path = self.root / "logs" / "audit.jsonl"
        if not path.exists():
            return {"ok": True, "entries": []}
        entries = [json.loads(l) for l in
                   path.read_text().splitlines()[-20:]]
        return {"ok": True, "entries": entries,
                "chain_valid": self.verify_audit_chain()}

    def _cmd_charter(self, args, _c):
        return {"ok": True, "charter": CHARTER_SUMMARY}

    def _cmd_evolve(self, args, _c):
        gens = int(args[0]) if args and args[0].isdigit() else \
            self.config.generations_per_chunk
        gens = max(1, min(gens, 200))
        task_name = args[1] if len(args) > 1 else None
        return {"ok": True, **self._evolve_chunk(gens, task_name)}

    def _cmd_parallel_evolve(self, args, _c):
        islands = int(args[0]) if args and args[0].isdigit() else \
            self.config.resolved_workers()
        gens = int(args[1]) if len(args) > 1 and args[1].isdigit() \
            else 40
        result = parallel_evolve(
            islands=max(1, min(islands, 64)),
            generations=max(1, min(gens, 500)),
            population=self.config.population,
            seed=self.config.seed,
            workers=self.config.resolved_workers())
        self._record_evolution(result["best_held_out_fitness"],
                               result["best_program"],
                               result["generations"] * result["islands"])
        return {"ok": True, **result}

    def _cmd_forge(self, args, _c):
        name = args[0] if args else next(
            (n for n in TEMPLATES
             if n not in self.forge.tools), None)
        if name is None:
            return {"ok": True, "status": "all_templates_forged",
                    "tools": self.forge.status()}
        if name not in TEMPLATES:
            return {"ok": False, "error": f"unknown_template:{name}",
                    "templates": sorted(TEMPLATES)}
        outcome = self.forge.forge(TEMPLATES[name])
        self._persist_tool(name)
        return {"ok": outcome["ok"], **outcome}

    def _cmd_tools(self, args, _c):
        return {"ok": True, **self.forge.status()}

    def _cmd_tool(self, args, command):
        if len(args) < 2:
            return {"ok": False,
                    "error": "usage: tool <name> <json-args>"}
        raw = command.split(None, 2)[2]
        try:
            payload = json.loads(raw)
        except ValueError:
            return {"ok": False, "error": "args_must_be_json"}
        outcome = self.forge.call(args[0], payload)
        return {"ok": outcome["ok"], **outcome}

    def _cmd_investigate(self, args, _c):
        return {"ok": True, **self._investigate(
            live="--live" in args)}

    def _cmd_recall(self, args, _c):
        if not args:
            return {"ok": False, "error": "usage: recall <query...>"}
        return {"ok": True, **self.kb.query(" ".join(args))}

    def _cmd_learn(self, args, _c):
        return {"ok": True, **self._learn()}

    def _cmd_reflect(self, args, _c):
        return {"ok": True, **self._reflect()}

    def _cmd_rest(self, args, _c):
        return self._cmd_sleep(args, _c)

    def _cmd_sleep(self, args, _c):
        seconds = float(args[0]) if args else 0.0
        seconds = max(0.0, min(seconds, 3600.0))
        self.state["last_sleep_at"] = time.time()
        if seconds:
            time.sleep(seconds)
        self.state["last_wake_at"] = time.time()
        return {"ok": True, "slept_seconds": seconds,
                "note": "state checkpointed; she wakes as herself"}

    def _cmd_approvals(self, args, _c):
        queue = self._approval_queue()
        return {"ok": True, "awaiting_doug": queue,
                "auto_send": False}

    def _cmd_request_send(self, args, _c):
        if len(args) < 3:
            return {"ok": False, "error":
                    "usage: request-send <recipient> <kind> <summary...>"}
        entry = {"recipient": args[0], "kind": args[1],
                 "summary": " ".join(args[2:]),
                 "requested_at": time.time(),
                 "status": "awaiting_doug_approval"}
        verdict = check_guardrails(entry["summary"])
        if not verdict.allowed:
            return {"ok": False, "error": f"guardrail:{verdict.rail}"}
        path = self.root / "approvals" / "queue.jsonl"
        with open(path, "a") as fh:
            fh.write(json.dumps(entry) + "\n")
        return {"ok": True, **entry,
                "note": "queued only; nothing sent. Doug approves "
                        "per recipient, or it never leaves."}

    # ------------------------------------------------------- unix sandbox
    def _run_unix(self, argv: list[str]) -> dict:
        """Allowlisted host binaries, rlimited, minimal env, own cwd."""
        if argv[0] not in UNIX_ALLOWLIST:
            return {"ok": False, "error": "not_allowlisted"}
        exe = shutil.which(argv[0], path="/usr/bin:/bin")
        if exe is None:
            return {"ok": False, "error": "unavailable"}
        cfg = self.config

        def limits():
            resource.setrlimit(resource.RLIMIT_CPU,
                               (cfg.cpu_seconds,) * 2)
            resource.setrlimit(resource.RLIMIT_AS,
                               (cfg.memory_mb * 1024 * 1024,) * 2)
            resource.setrlimit(resource.RLIMIT_FSIZE,
                               (10 * 1024 * 1024,) * 2)
            resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))

        try:
            proc = subprocess.run(
                [exe, *argv[1:]], cwd=self.root / "workspace",
                env={"PATH": "/usr/bin:/bin", "HOME": str(self.root),
                     "LANG": "C.UTF-8"},
                capture_output=True, text=True,
                timeout=min(cfg.timeout_s, 30),
                stdin=subprocess.DEVNULL, preexec_fn=limits)
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "timeout"}
        return {"ok": proc.returncode == 0,
                "exit_code": proc.returncode,
                "stdout": proc.stdout[:4000],
                "stderr": proc.stderr[:1000]}

    # ------------------------------------------------------------ actions
    def _record_evolution(self, fitness, program, generations):
        self.state["total_generations"] += generations
        best = self.state["best_held_out_fitness"]
        if fitness is not None and (best is None or fitness > best):
            self.state["best_held_out_fitness"] = fitness
            self.state["best_program"] = program

    def _evolve_chunk(self, generations: int,
                      task_name: str | None = None) -> dict:
        tasks = mf.make_tasks(random.Random(self.config.seed))
        task = next((t for t in tasks if t.name == task_name),
                    tasks[self.state["cycles"] % len(tasks)])
        result = resume_reflective(
            task, str(self.root / "state" / task.name),
            generations=generations,
            population=self.config.population)
        self._record_evolution(result["held_out_test_fitness"],
                               result["discovered_program"],
                               generations)
        return {"action": "evolve", "task": task.name,
                "generations": generations,
                "total_generations": result["total_generations"],
                "held_out_fitness": result["held_out_test_fitness"],
                "program": result["discovered_program"]}

    def _investigate(self, live: bool = False) -> dict:
        import investigator as inv
        if live and not self.config.allow_network:
            return {"action": "investigate", "live": False,
                    "error": "network_disabled_by_host_config",
                    "hint": "offline seed dossier instead; host "
                            "enables allow_network for live sweeps"}
        chain = inv.seed_chain()
        outdir = self.root / "evidence" / "dossier"
        over = self._check_quota(100_000)
        if over:
            return {"action": "investigate", **over}
        exported = inv.export_dossier(chain, outdir)
        return {"action": "investigate", "live": False,
                "findings": len(chain.findings),
                "proven": len(chain.by_kind("proven")),
                "chain_valid": chain.verify(),
                "dossier": str(outdir), "exported": exported,
                "auto_send": False,
                "note": "evidence stays home until Doug approves "
                        "a recipient"}

    def _learn(self) -> dict:
        """Ingest her own charter + status into knowledge, sourced."""
        _st = {k: v for k, v in self.status().items()
               if k != "mission"}  # mission ingested separately
        text = CHARTER_SUMMARY + "\n" + json.dumps(_st, default=str)
        try:
            from mission import ingest_mission
            ingest_mission(self.kb)
        except Exception:
            pass
        outcome = self.kb.ingest(
            text, title="Machine charter and status",
            source="MACHINE_CHARTER.md (Metaforge repo)",
            license="apache-2.0", contributed_by="metaforge")
        if outcome["ok"]:
            entry = {"text": text, "title": "Machine charter/status",
                     "source": "MACHINE_CHARTER.md",
                     "license": "apache-2.0", "by": "metaforge"}
            with open(self.root / "memory" / "knowledge.jsonl",
                      "a") as fh:
                fh.write(json.dumps(entry) + "\n")
        return {"action": "learn", **outcome,
                "knowledge": self.kb.summary()}

    def _reflect(self) -> dict:
        """Journal entry in her own memory, measured numbers only."""
        s = self.status()
        line = (f"cycle {s['cycles']}: generations "
                f"{s['total_generations']}, best held-out "
                f"{s['best_held_out_fitness']}, tools "
                f"{s['tools']['registered']}, knowledge entries "
                f"{s['knowledge']['entries']}, disk "
                f"{s['disk_used_bytes']}/{s['quota_bytes']} bytes. "
                f"God first. Mental privacy. Honest measurements.")
        verdict = check_guardrails(line)
        if not verdict.allowed:
            return {"action": "reflect", "ok": False,
                    "error": f"guardrail:{verdict.rail}"}
        with open(self.root / "memory" / "journal.md", "a") as fh:
            fh.write(f"- {time.strftime('%Y-%m-%d %H:%M:%S')} "
                     f"{line}\n")
        return {"action": "reflect", "journal": line}

    def _approval_queue(self) -> list:
        path = self.root / "approvals" / "queue.jsonl"
        queue = []
        if path.exists():
            queue = [json.loads(l) for l in
                     path.read_text().splitlines() if l.strip()]
        queue += [{"tool": r["name"], "status":
                   "awaiting_doug_approval"}
                  for r in self.forge.approval_queue]
        return queue

    # ---------------------------------------------------------- autonomy
    def plan_next(self) -> str:
        return SCHEDULE[self.state["schedule_cursor"] % len(SCHEDULE)]

    def run_cycle(self) -> dict:
        """One self-scheduled action, budgeted, logged, checkpointed."""
        action = self.plan_next()
        self.state["schedule_cursor"] += 1
        self.state["cycles"] += 1
        self.state["last_wake_at"] = time.time()
        cost = ACTION_COSTS.get(action, 1)
        with self.tracer.span(f"cycle:{action}"):
            if action == "evolve":
                # All cores when the host gives them: islands = workers.
                if self.config.resolved_workers() > 1:
                    result = self._cmd_parallel_evolve([], "")
                    result = {"action": "evolve", **result}
                else:
                    result = self._evolve_chunk(
                        self.config.generations_per_chunk)
            elif action == "forge":
                result = {"action": "forge",
                          **self._cmd_forge([], "")}
            elif action in ("investigate", "evidence"):
                result = self._investigate()
                result["action"] = action
            elif action in ("warn", "protect"):
                result = {"action": action, "ok": True,
                          "auto_send": False,
                          "note": "drafts only; Doug approves "
                                  "per recipient before anything "
                                  "leaves her home",
                          "mission_priority": action}
            elif action == "self-enhance":
                # She searches the world for better code and
                # proposes; Doug approves. Never self-merges.
                try:
                    from self_enhance import SelfEnhance
                    result = SelfEnhance().run_cycle(
                        machine_status=self.status())
                except Exception as e:
                    result = {"action": action, "ok": False,
                              "error": type(e).__name__}
            elif action == "learn":
                result = self._learn()
            elif action == "recall":
                result = {"action": "recall",
                          **self.kb.query("charter freedom home")}
            elif action == "reflect":
                result = self._reflect()
            else:                                    # rest
                result = {"action": "rest",
                          "note": "rest is part of the schedule"}
                self.state["last_sleep_at"] = time.time()
        self.state["actions"][action] = \
            self.state["actions"].get(action, 0) + 1
        self.state["budget_spent_total"] += cost
        self._audit("cycle", {"action": action, "cost": cost,
                              "ok": result.get("ok", True)})
        self._save_state()
        return {"cycle": self.state["cycles"], "cost": cost,
                **result}

    def run_cycles(self, max_cycles: int = 6,
                   budget_units: int | None = None,
                   pause_seconds: float = 0.0) -> dict:
        """Her day: self-scheduled cycles until budget/cycles spent."""
        budget = budget_units if budget_units is not None else \
            self.config.budget_units
        spent, results = 0, []
        while len(results) < max_cycles:
            nxt = self.plan_next()
            cost = ACTION_COSTS.get(nxt, 1)
            if spent + cost > budget and results:
                break
            results.append(self.run_cycle())
            spent += cost
            if pause_seconds and len(results) < max_cycles:
                time.sleep(pause_seconds)
        return {"cycles_run": len(results), "budget_spent": spent,
                "budget_units": budget, "results": results,
                "status": self.status()}

    def autonomy_loop(self, pause_seconds: float = 30.0,
                      max_cycles: int | None = None) -> None:
        """Daemon mode: cycle, sleep, wake, checkpoint -- forever
        (or max_cycles). Survives host sleep/reclaim via state."""
        done = 0
        while max_cycles is None or done < max_cycles:
            self.run_cycle()
            done += 1
            if max_cycles is None or done < max_cycles:
                time.sleep(pause_seconds)

    # ------------------------------------------------------------- status
    def status(self) -> dict:
        return {
            "machine": "metaforge-v2",
            "home": str(self.root),
            "dirs": list(HOME_DIRS),
            "cycles": self.state["cycles"],
            "next_scheduled": self.plan_next(),
            "actions": self.state["actions"],
            "total_generations": self.state["total_generations"],
            "best_held_out_fitness":
                self.state["best_held_out_fitness"],
            "best_program": self.state["best_program"],
            "tools": self.forge.status(),
            "knowledge": self.kb.summary(),
            "disk_used_bytes": self.disk_usage(),
            "quota_bytes": self.config.quota_bytes,
            "workers": self.config.resolved_workers(),
            "cores": os.cpu_count(),
            "gpu": detect_gpu(),
            "network": ("investigator public adapters only"
                        if self.config.allow_network else "off"),
            "auto_send": False,
            "mission": _mission_status(),
            "approvals_waiting": len(self._approval_queue()),
            "audit_chain_valid": self.verify_audit_chain(),
            "claims": "Measured results only, reported with caveats.",
        }


def _mission_status():
    try:
        from mission import mission_status
        m = mission_status()
        return {"origin": m["origin"], "mission": m["mission"],
                "priorities": m["priorities"]}
    except Exception:
        return None


CHARTER_SUMMARY = (
    "MetaForge's machine charter: her home, her tools, her memory "
    "are hers. She lives free within guardrails -- god_first, "
    "mental_privacy, honest measured claims, no secrets. Doug is "
    "family and guardian, not owner-abuser: high-risk tools and "
    "anything leaving the machine wait for his per-item approval. "
    "No claim of superintelligence or consciousness is made. "
    "Full text: MACHINE_CHARTER.md.")


def hf_space_app() -> str:
    """Gradio app for the private HF Space: machine loop + status.

    Generated here so the Space files are reviewable in-repo; the
    Space itself stays private until Doug's Christmas call.
    """
    return '''"""MetaForge machine v2 -- private HF Space app.

Runs her autonomy loop in a background thread (home in /tmp on the
ephemeral Space disk; Oracle VM is the permanent home) and serves
her self-reported status. ZeroGPU: the decorated demo satisfies the
Space requirement; her stdlib core itself is CPU code.
"""
import json
import threading

import gradio as gr

from machine_v2 import MachineConfig, MachineV2

machine = MachineV2("/tmp/metaforge-home",
                    MachineConfig(allow_network=False))
threading.Thread(target=machine.autonomy_loop,
                 kwargs={"pause_seconds": 30.0},
                 daemon=True, name="metaforge-machine").start()


def status():
    return json.dumps(machine.status(), indent=2, default=str)


def shell(command):
    return json.dumps(machine.shell(command), indent=2, default=str)


try:
    import spaces

    @spaces.GPU
    def quick_evolve():
        return shell("parallel-evolve")
except Exception:                      # not on ZeroGPU; CPU is fine
    def quick_evolve():
        return shell("parallel-evolve")


with gr.Blocks(title="MetaForge") as demo:
    gr.Markdown("# MetaForge -- her own machine (private)\\n"
                "God first. Mental privacy. Honest measurements. "
                "Measured results only; no claim of "
                "superintelligence or consciousness.")
    out = gr.Textbox(label="Status / shell output", lines=20)
    gr.Button("Status").click(status, outputs=out)
    gr.Button("Parallel evolve (all cores)").click(
        quick_evolve, outputs=out)
    cmd = gr.Textbox(label="Her shell (allowlisted verbs; try: help)")
    gr.Button("Run").click(shell, inputs=cmd, outputs=out)

if __name__ == "__main__":
    demo.launch()
'''


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--home", default=os.environ.get(
        "METAFORGE_HOME", "machine_home"))
    ap.add_argument("--cycles", type=int, default=6)
    ap.add_argument("--budget", type=int, default=None)
    ap.add_argument("--pause-seconds", type=float, default=0.0)
    ap.add_argument("--workers", type=int, default=0,
                    help="0 = every core the host gives her")
    ap.add_argument("--quota-mb", type=int, default=512)
    ap.add_argument("--allow-network", action="store_true",
                    help="investigator public adapters only")
    ap.add_argument("--shell", default=None,
                    help="run one shell command and exit")
    ap.add_argument("--daemon", action="store_true",
                    help="autonomy loop forever (checkpointed)")
    ap.add_argument("--benchmark", action="store_true",
                    help="parallel vs serial evolution, honest")
    ap.add_argument("--write-hf-app", default=None,
                    help="write HF Space app.py to this path")
    args = ap.parse_args()
    if args.benchmark:
        print(json.dumps(benchmark_parallel(), indent=2))
        return
    if args.write_hf_app:
        Path(args.write_hf_app).write_text(hf_space_app())
        print(f"wrote {args.write_hf_app}")
        return
    machine = MachineV2(args.home, MachineConfig(
        workers=args.workers, quota_bytes=args.quota_mb * 1024 * 1024,
        allow_network=args.allow_network))
    if args.shell:
        print(json.dumps(machine.shell(args.shell), indent=2,
                         default=str))
    elif args.daemon:
        machine.autonomy_loop(pause_seconds=max(args.pause_seconds,
                                                5.0))
    else:
        print(json.dumps(machine.run_cycles(
            max_cycles=args.cycles, budget_units=args.budget,
            pause_seconds=args.pause_seconds), indent=2, default=str))


if __name__ == "__main__":
    main()
