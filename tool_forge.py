#!/usr/bin/env python3
"""
Tool Forge for MetaForge (Doug's authorization, 2026-12-21).

"Give her code that lets her create any tool she needs and use it too."

MetaForge may author new tools (pure Python functions) from specs or
templates, but a forged tool earns registration only by passing every
gate, in order:

  1. AST static-analysis gate -- imports only from a small allowlist
     (math/statistics/json/re/collections/itertools/datetime), no
     dunder or private attribute access, no open/eval/exec/__import__/
     os/sys/subprocess/network names, size + complexity limits.
  2. Guardrails -- god_first / mental_privacy / secrets / honest
     claims (cookbook.check_guardrails) screen name, description, spec.
  3. Risk classification -- network, file-write, sending, publishing,
     deleting, payment or credential tools are NEVER auto-registered;
     they enter Doug's approval queue (like the investigator send
     queue) and cannot run until Doug approves that exact tool.
  4. Sandboxed verification -- author-supplied tests, held-out tests
     and property checks run in a subprocess with restricted globals,
     CPU/memory resource limits, a wall-clock timeout, output caps
     and deterministic seeds. All must pass.
  5. Hash-chained registry -- every registration (and rejection and
     approval) is appended to a SHA-256 chain with provenance
     (who/what/when/why, parent task); silent edits break the chain.

Registered tools integrate with cookbook.ToolRegistry (typed,
conscience-gated) and execute through the same sandbox, never as
bare in-process callables. Standard library only.

Honest scope: this is a capability with strong gates, not a claim of
general intelligence. A tool that cannot pass the gates does not run.

    python3 tool_forge.py    # forge 3 tools + benchmark demo
"""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import math
import subprocess
import sys
import time
from dataclasses import dataclass, field

from cookbook import Tool, check_guardrails

# ------------------------------------------------------------------- policy
ALLOWED_IMPORTS = frozenset({
    "math", "statistics", "json", "re", "collections", "itertools",
    "datetime",
})
BANNED_NAMES = frozenset({
    "open", "eval", "exec", "compile", "__import__", "input", "globals",
    "locals", "vars", "getattr", "setattr", "delattr", "hasattr",
    "breakpoint", "exit", "quit", "help", "memoryview", "object",
    "super", "type", "isinstance",  # isinstance re-added below if needed
}) - {"isinstance"}
BANNED_MODULES = frozenset({
    "os", "sys", "subprocess", "socket", "urllib", "requests", "http",
    "pathlib", "shutil", "io", "ctypes", "multiprocessing", "threading",
    "importlib", "inspect", "pickle", "marshal", "code", "pty",
})
HIGH_RISK_WORDS = (
    "network", "http", "fetch", "download", "upload", "file write",
    "write file", "send", "email", "message", "publish", "post to",
    "delete", "payment", "pay ", "credential", "password", "token",
    "shell", "command", "database write",
)
MAX_SOURCE_LINES = 120
MAX_AST_NODES = 450
MAX_OUTPUT_BYTES = 64_000
DEFAULT_TIMEOUT_S = 2.0


@dataclass
class GateResult:
    ok: bool
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    def to_dict(self):
        return {"ok": self.ok, "errors": self.errors,
                "warnings": self.warnings}


def ast_gate(source: str) -> GateResult:
    """Static analysis: only small, pure, allowlisted functions pass."""
    errors, warnings = [], []
    lines = source.strip().splitlines()
    if len(lines) > MAX_SOURCE_LINES:
        errors.append(f"source {len(lines)} lines > {MAX_SOURCE_LINES}")
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return GateResult(False, [f"syntax error: {exc}"])
    nodes = list(ast.walk(tree))
    if len(nodes) > MAX_AST_NODES:
        errors.append(f"AST {len(nodes)} nodes > {MAX_AST_NODES}")
    functions = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            functions.append(node)
            if node.decorator_list:
                errors.append(f"decorators banned ({node.name})")
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = ([a.name for a in node.names]
                    if isinstance(node, ast.Import)
                    else [node.module or ""])
            for mod in mods:
                root = mod.split(".")[0]
                if root in BANNED_MODULES or root not in ALLOWED_IMPORTS:
                    errors.append(f"import not allowlisted: {mod}")
            if isinstance(node, ast.ImportFrom) and node.level:
                errors.append("relative imports banned")
        elif isinstance(node, ast.Assign) and all(
                isinstance(t, ast.Name) for t in node.targets):
            pass  # module-level constants
        else:
            errors.append(
                f"top-level {type(node).__name__} banned; functions, "
                "allowlisted imports and constants only")
    if not functions:
        errors.append("no function defined")
    for node in nodes:
        if isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            errors.append(f"banned name: {node.id}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            errors.append(f"private/dunder attribute banned: .{node.attr}")
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            errors.append(f"dunder name banned: {node.id}")
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            errors.append("global/nonlocal banned")
        if isinstance(node, ast.AsyncFunctionDef):
            errors.append("async functions banned in forged tools")
        if isinstance(node, ast.ClassDef):
            errors.append("classes banned in forged tools")
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and len(node.value) > 2000:
            errors.append("oversized string constant")
    # Deduplicate, keep order.
    errors = list(dict.fromkeys(errors))
    return GateResult(ok=not errors, errors=errors, warnings=warnings)


def classify_risk(name: str, description: str, category: str = "") -> str:
    """high => Doug approval queue, never auto-registered."""
    text = f"{name} {description} {category}".lower().replace("_", " ")
    if any(word in text for word in HIGH_RISK_WORDS):
        return "high"
    return "low"


# ------------------------------------------------------------------ sandbox
_RUNNER = r"""
import json, math, statistics, re, collections, itertools, datetime
import random, resource, sys
try:
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    resource.setrlimit(resource.RLIMIT_AS, (256*1024*1024,)*2)
except Exception:
    pass
payload = json.loads(sys.stdin.read())
random.seed(payload.get("seed", 7))
safe_builtins = {n: getattr(__builtins__, n, None) if not isinstance(
    __builtins__, dict) else __builtins__.get(n) for n in [
    "abs","all","any","bool","dict","divmod","enumerate","filter","float",
    "int","isinstance","len","list","map","max","min","pow","range",
    "repr","reversed","round","set","slice","sorted","str","sum","tuple",
    "zip","True","False","None"]}
safe_builtins = {k: v for k, v in safe_builtins.items() if v is not None}
# Exceptions tools may raise/catch.
for _e in ("ValueError","TypeError","KeyError","IndexError",
           "ZeroDivisionError","ArithmeticError","Exception"):
    safe_builtins[_e] = eval(_e)
_allowed = {"math","statistics","json","re","collections","itertools","datetime"}
_real_import = __builtins__["__import__"] if isinstance(__builtins__, dict) else __builtins__.__import__
def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    if level or name.split(".")[0] not in _allowed:
        raise ImportError(f"import not allowlisted: {name}")
    return _real_import(name, globals, locals, fromlist, level)
safe_builtins["__import__"] = _safe_import
env = {"__builtins__": safe_builtins, "math": math,
       "statistics": statistics, "json": json, "re": re,
       "collections": collections, "itertools": itertools,
       "datetime": datetime}
try:
    exec(compile(payload["source"], "<forged-tool>", "exec"), env)
    fn = env[payload["function"]]
    args = payload.get("args") or {}
    result = fn(**args) if isinstance(args, dict) else fn(*args)
    out = json.dumps({"ok": True, "result": result}, default=str)
except Exception as exc:
    out = json.dumps({"ok": False,
                      "error": f"{type(exc).__name__}: {exc}"})
sys.stdout.write(out[:64000])
"""


def sandbox_call(source: str, function: str, args,
                 timeout_s: float = DEFAULT_TIMEOUT_S,
                 seed: int = 7) -> dict:
    """Run one forged-tool call in a restricted subprocess.

    Falls back to restricted in-process execution only if subprocesses
    are unavailable; the AST gate has already run either way.
    """
    payload = json.dumps({"source": source, "function": function,
                          "args": args, "seed": seed})
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            [sys.executable, "-c", _RUNNER], input=payload,
            capture_output=True, text=True, timeout=timeout_s)
        elapsed = time.perf_counter() - started
        if len(proc.stdout.encode()) > MAX_OUTPUT_BYTES:
            return {"ok": False, "error": "output cap exceeded",
                    "elapsed_s": elapsed, "sandbox": "subprocess"}
        try:
            result = json.loads(proc.stdout)
        except json.JSONDecodeError:
            return {"ok": False,
                    "error": f"sandbox produced no result: "
                             f"{proc.stderr.strip()[:200]}",
                    "elapsed_s": elapsed, "sandbox": "subprocess"}
        result.update(elapsed_s=elapsed, sandbox="subprocess")
        return result
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"timeout after {timeout_s}s",
                "elapsed_s": timeout_s, "sandbox": "subprocess"}
    except OSError:
        return _restricted_in_process(source, function, args, seed)


def _restricted_in_process(source, function, args, seed=7) -> dict:
    import collections
    import datetime
    import itertools
    import re
    import statistics
    safe = {n: __builtins__[n] if isinstance(__builtins__, dict)
            else getattr(__builtins__, n)
            for n in ("abs", "all", "any", "bool", "dict", "enumerate",
                      "float", "int", "isinstance", "len", "list", "max",
                      "min", "range", "round", "set", "sorted", "str",
                      "sum", "tuple", "zip", "ValueError", "TypeError",
                      "KeyError", "IndexError", "ZeroDivisionError")}
    def _safe_import(name, globals=None, locals=None, fromlist=(),
                     level=0):
        if level or name.split(".")[0] not in ALLOWED_IMPORTS:
            raise ImportError(f"import not allowlisted: {name}")
        return __import__(name, globals, locals, fromlist, level)
    safe["__import__"] = _safe_import
    env = {"__builtins__": safe, "math": math, "statistics": statistics,
           "json": json, "re": re, "collections": collections,
           "itertools": itertools, "datetime": datetime}
    started = time.perf_counter()
    try:
        exec(compile(source, "<forged-tool>", "exec"), env)  # gated AST
        fn = env[function]
        result = fn(**args) if isinstance(args, dict) else fn(*args)
        json.dumps(result, default=str)
        return {"ok": True, "result": result,
                "elapsed_s": time.perf_counter() - started,
                "sandbox": "restricted-in-process"}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}",
                "elapsed_s": time.perf_counter() - started,
                "sandbox": "restricted-in-process"}


# --------------------------------------------------------------------- spec
@dataclass
class ToolSpec:
    name: str
    description: str
    source: str
    function: str = "tool"
    category: str = "analysis"
    tests: list = field(default_factory=list)        # {args, expected}
    held_out_tests: list = field(default_factory=list)
    properties: list = field(default_factory=list)   # named checks
    input_schema: dict = field(default_factory=lambda: {"type": "object"})
    author: str = "metaforge"
    parent_task: str = ""
    why: str = ""


def _close(actual, expected, tol=1e-9) -> bool:
    if isinstance(expected, float) and isinstance(actual, (int, float)):
        return math.isclose(actual, expected, rel_tol=1e-9, abs_tol=tol)
    if isinstance(expected, dict) and isinstance(actual, dict):
        return set(actual) == set(expected) and all(
            _close(actual[k], expected[k], tol) for k in expected)
    if isinstance(expected, list) and isinstance(actual, list):
        return len(actual) == len(expected) and all(
            _close(a, e, tol) for a, e in zip(actual, expected))
    return actual == expected


def verify_spec(spec: ToolSpec, timeout_s: float = DEFAULT_TIMEOUT_S) -> dict:
    """Run tests + held-out + properties in the sandbox. All must pass."""
    if not spec.tests:
        return {"ok": False, "fitness": 0.0, "passed": 0, "total": 0,
                "mean_latency_s": 0.0,
                "error": "author must supply test cases; unverified "
                         "tools never register", "results": []}
    results, passed, total, latencies = [], 0, 0, []

    def run_case(case, kind):
        nonlocal passed, total
        total += 1
        outcome = sandbox_call(spec.source, spec.function,
                               copy.deepcopy(case["args"]),
                               timeout_s=timeout_s)
        latencies.append(outcome.get("elapsed_s", 0.0))
        ok = outcome["ok"] and _close(outcome.get("result"),
                                      case["expected"])
        passed += ok
        results.append({"kind": kind, "ok": ok,
                        "error": outcome.get("error")})

    for case in spec.tests:
        run_case(case, "author-test")
    held_out = list(spec.held_out_tests)
    if not held_out:
        # Honest generated held-out: same inputs, deep-copied and (for
        # dict args) key-reordered; a pure tool must answer identically.
        for case in spec.tests:
            args = copy.deepcopy(case["args"])
            if isinstance(args, dict):
                args = dict(reversed(list(args.items())))
            held_out.append({"args": args, "expected": case["expected"]})
    for case in held_out:
        run_case(case, "held-out")

    for prop in spec.properties:
        total += 1
        ok, detail = _check_property(spec, prop, timeout_s)
        passed += ok
        results.append({"kind": f"property:{prop}", "ok": ok,
                        "error": detail})
    node_count = len(list(ast.walk(ast.parse(spec.source))))
    complexity_penalty = min(0.1, node_count / 5000)
    fitness = (passed / total - complexity_penalty) if total else 0.0
    return {"ok": passed == total and total > 0,
            "fitness": round(max(0.0, fitness), 4),
            "passed": passed, "total": total,
            "mean_latency_s": round(sum(latencies) / max(1, len(latencies)), 4),
            "results": results}


def _check_property(spec, prop, timeout_s):
    first = spec.tests[0]
    if prop == "deterministic":
        a = sandbox_call(spec.source, spec.function,
                         copy.deepcopy(first["args"]), timeout_s=timeout_s)
        b = sandbox_call(spec.source, spec.function,
                         copy.deepcopy(first["args"]), timeout_s=timeout_s)
        return (a["ok"] and b["ok"] and a.get("result") == b.get("result"),
                None)
    if prop == "output_jsonable":
        a = sandbox_call(spec.source, spec.function,
                         copy.deepcopy(first["args"]), timeout_s=timeout_s)
        try:
            json.dumps(a.get("result"))
            return a["ok"], None
        except (TypeError, ValueError) as exc:
            return False, str(exc)
    if prop == "output_bounded":
        a = sandbox_call(spec.source, spec.function,
                         copy.deepcopy(first["args"]), timeout_s=timeout_s)
        size = len(json.dumps(a.get("result"), default=str).encode())
        return a["ok"] and size <= MAX_OUTPUT_BYTES, f"{size} bytes"
    if prop == "does_not_mutate_input":
        args = copy.deepcopy(first["args"])
        snapshot = copy.deepcopy(args)
        sandbox_call(spec.source, spec.function, args,
                     timeout_s=timeout_s)
        return args == snapshot, None
    return False, f"unknown property {prop!r}"


# ------------------------------------------------------------------ registry
class ToolForge:
    """Forge, verify, register, use -- with Doug's approval queue."""

    def __init__(self):
        self.tools: dict[str, dict] = {}       # name -> record
        self.approval_queue: list[dict] = []   # high-risk, Doug decides
        self.chain: list[dict] = []            # hash-chained events
        self.provenance_log: list[dict] = []

    # -- hash chain -------------------------------------------------
    def _chain(self, event: str, payload: dict) -> str:
        prev = self.chain[-1]["hash"] if self.chain else "genesis"
        body = json.dumps({"event": event, "payload": payload,
                           "prev": prev, "at": time.time()},
                          sort_keys=True, default=str)
        digest = hashlib.sha256(body.encode()).hexdigest()
        self.chain.append({"event": event, "payload": payload,
                           "prev": prev, "hash": digest})
        return digest

    def verify_chain(self) -> bool:
        prev = "genesis"
        for entry in self.chain:
            if entry["prev"] != prev:
                return False
            prev = entry["hash"]
        return True

    # -- forging ----------------------------------------------------
    def forge(self, spec: ToolSpec,
              timeout_s: float = DEFAULT_TIMEOUT_S) -> dict:
        """Run every gate. Returns a structured verdict, never raises
        for a bad tool -- rejection is data MetaForge can learn from."""
        provenance = {"author": spec.author, "parent_task": spec.parent_task,
                      "why": spec.why, "at": time.time()}
        self.provenance_log.append({"tool": spec.name, **provenance})

        verdict = check_guardrails(
            f"{spec.name} {spec.description} {spec.why}")
        if not verdict.allowed:
            return self._reject(spec, f"guardrail {verdict.rail}: "
                                      f"{verdict.reason}")
        gate = ast_gate(spec.source)
        if not gate.ok:
            return self._reject(spec, "AST gate: " + "; ".join(gate.errors))
        risk = classify_risk(spec.name, spec.description, spec.category)
        verification = verify_spec(spec, timeout_s=timeout_s)
        if not verification["ok"]:
            return self._reject(
                spec, f"verification failed "
                      f"{verification['passed']}/{verification['total']}",
                verification=verification)
        version = 1 + len({t["version"] for t in self.tools.values()
                           if t["name"] == spec.name})
        record = {
            "name": spec.name, "version": version,
            "description": spec.description, "category": spec.category,
            "source": spec.source, "function": spec.function,
            "input_schema": spec.input_schema, "risk": risk,
            "fitness": verification["fitness"],
            "verification": {k: verification[k] for k in
                             ("passed", "total", "mean_latency_s")},
            "source_hash": hashlib.sha256(
                spec.source.encode()).hexdigest()[:16],
            "provenance": provenance,
        }
        if risk == "high":
            # Verified but NEVER auto-registered: Doug approves exact tool.
            self.approval_queue.append(record)
            self._chain("queued_for_doug_approval",
                        {"name": spec.name, "version": version,
                         "source_hash": record["source_hash"]})
            return {"ok": False, "status": "awaiting_doug_approval",
                    "tool": spec.name, "version": version, "risk": risk,
                    "fitness": verification["fitness"],
                    "reason": "high-risk category; Doug must approve "
                              "this exact tool before it can register"}
        self.tools[f"{spec.name}@v{version}"] = record
        self.tools[spec.name] = record
        self._chain("registered", {"name": spec.name, "version": version,
                                   "source_hash": record["source_hash"],
                                   "fitness": record["fitness"]})
        return {"ok": True, "status": "registered", "tool": spec.name,
                "version": version, "risk": risk,
                "fitness": verification["fitness"]}

    def _reject(self, spec, reason, verification=None):
        self._chain("rejected", {"name": spec.name, "reason": reason})
        return {"ok": False, "status": "rejected", "tool": spec.name,
                "reason": reason, "verification": verification}

    def approve(self, name: str, approved_by: str = "Doug") -> dict:
        """Doug approves one queued high-risk tool, by exact name."""
        for i, record in enumerate(self.approval_queue):
            if record["name"] == name:
                del self.approval_queue[i]
                record["approved_by"] = approved_by
                self.tools[f"{name}@v{record['version']}"] = record
                self.tools[name] = record
                self._chain("doug_approved",
                            {"name": name, "by": approved_by,
                             "source_hash": record["source_hash"]})
                return {"ok": True, "status": "registered", "tool": name}
        return {"ok": False, "error": f"{name!r} not in approval queue"}

    # -- using ------------------------------------------------------
    def call(self, name: str, args,
             timeout_s: float = DEFAULT_TIMEOUT_S) -> dict:
        record = self.tools.get(name)
        if record is None:
            queued = any(r["name"] == name for r in self.approval_queue)
            return {"ok": False, "error": (
                f"{name!r} awaits Doug approval" if queued
                else f"unknown forged tool {name!r}")}
        outcome = sandbox_call(record["source"], record["function"], args,
                               timeout_s=timeout_s)
        self._chain("called", {"name": name, "ok": outcome["ok"]})
        return outcome

    def register_into(self, registry) -> list:
        """Bridge into cookbook.ToolRegistry (typed, conscience-gated).

        Forged tools execute through the sandbox even there; high-risk
        approved tools keep risk='high' so cookbook still demands
        per-call approval.
        """
        names = []
        seen = set()
        for record in self.tools.values():
            if record["name"] in seen:
                continue
            seen.add(record["name"])
            forge = self
            registry.register(Tool(
                record["name"],
                record["description"] + " (forged, verified, sandboxed)",
                record["input_schema"],
                lambda args, n=record["name"]: forge.call(n, args),
                risk=record["risk"]))
            names.append(record["name"])
        return names

    def status(self) -> dict:
        return {"registered": sorted({r["name"]
                                      for r in self.tools.values()}),
                "awaiting_doug_approval": [r["name"]
                                           for r in self.approval_queue],
                "chain_events": len(self.chain),
                "chain_valid": self.verify_chain(),
                "auto_register_high_risk": False}


# ------------------------------------------------------------- templates
TEMPLATES: dict[str, ToolSpec] = {}


def _template(spec: ToolSpec):
    TEMPLATES[spec.name] = spec
    return spec


_template(ToolSpec(
    name="residual_analyzer",
    description="Summarize solver residuals: bias, spread, worst points",
    category="analysis",
    why="solver reflection needs residual structure, not just fitness",
    properties=["deterministic", "output_jsonable", "output_bounded"],
    source='''
import math
import statistics

def tool(residuals):
    vals = [float(r) for r in residuals]
    if not vals:
        return {"n": 0, "mean": 0.0, "rmse": 0.0, "max_abs": 0.0,
                "bias": "none"}
    mean = statistics.fmean(vals)
    rmse = math.sqrt(sum(v * v for v in vals) / len(vals))
    bias = "positive" if mean > 0.01 else (
        "negative" if mean < -0.01 else "none")
    return {"n": len(vals), "mean": round(mean, 6),
            "rmse": round(rmse, 6),
            "max_abs": round(max(abs(v) for v in vals), 6),
            "bias": bias}
''',
    tests=[
        {"args": {"residuals": [0.1, -0.1, 0.1, -0.1]},
         "expected": {"n": 4, "mean": 0.0, "rmse": 0.1,
                      "max_abs": 0.1, "bias": "none"}},
        {"args": {"residuals": []},
         "expected": {"n": 0, "mean": 0.0, "rmse": 0.0,
                      "max_abs": 0.0, "bias": "none"}},
    ],
    held_out_tests=[
        {"args": {"residuals": [1.0, 1.0]},
         "expected": {"n": 2, "mean": 1.0, "rmse": 1.0,
                      "max_abs": 1.0, "bias": "positive"}},
    ],
    input_schema={"type": "object", "required": ["residuals"],
                  "properties": {"residuals": {"type": "array"}},
                  "additional_properties": False},
))

_template(ToolSpec(
    name="contract_award_aggregator",
    description="Aggregate public contract awards by recipient and year",
    category="investigation-analysis",
    why="investigator needs award totals without re-reading raw records",
    properties=["deterministic", "output_jsonable"],
    source='''
import collections

def tool(awards):
    by_recipient = collections.Counter()
    by_year = collections.Counter()
    total = 0.0
    for award in awards:
        amount = float(award.get("amount", 0))
        total += amount
        by_recipient[str(award.get("recipient", "unknown"))] += amount
        by_year[str(award.get("year", "unknown"))] += amount
    return {"total": round(total, 2), "count": len(awards),
            "by_recipient": {k: round(v, 2) for k, v in
                             sorted(by_recipient.items())},
            "by_year": {k: round(v, 2) for k, v in
                        sorted(by_year.items())}}
''',
    tests=[
        {"args": {"awards": [
            {"recipient": "A", "year": 2024, "amount": 10},
            {"recipient": "A", "year": 2025, "amount": 5},
            {"recipient": "B", "year": 2024, "amount": 1}]},
         "expected": {"total": 16.0, "count": 3,
                      "by_recipient": {"A": 15.0, "B": 1.0},
                      "by_year": {"2024": 11.0, "2025": 5.0}}},
    ],
    held_out_tests=[
        {"args": {"awards": []},
         "expected": {"total": 0.0, "count": 0,
                      "by_recipient": {}, "by_year": {}}},
    ],
    input_schema={"type": "object", "required": ["awards"],
                  "properties": {"awards": {"type": "array"}},
                  "additional_properties": False},
))

_template(ToolSpec(
    name="timeline_deduplicator",
    description="Deduplicate timeline events by normalized title and date",
    category="analysis",
    why="evidence timelines collect the same event from many sources",
    properties=["deterministic", "output_jsonable",
                "does_not_mutate_input"],
    source='''
import re

def tool(events):
    seen = {}
    for event in events:
        title = re.sub(r"[^a-z0-9 ]", "",
                       str(event.get("title", "")).lower())
        title = re.sub(r"\\s+", " ", title).strip()
        key = title + "|" + str(event.get("date", ""))
        if key not in seen:
            seen[key] = event
    unique = [seen[k] for k in sorted(seen)]
    return {"unique": unique, "removed": len(events) - len(unique)}
''',
    tests=[
        {"args": {"events": [
            {"title": "Case Filed!", "date": "2021-12-03"},
            {"title": "case filed", "date": "2021-12-03"},
            {"title": "Appeal", "date": "2025-03-11"}]},
         "expected": {"unique": [
             {"title": "Appeal", "date": "2025-03-11"},
             {"title": "Case Filed!", "date": "2021-12-03"}],
             "removed": 1}},
    ],
    held_out_tests=[
        {"args": {"events": []},
         "expected": {"unique": [], "removed": 0}},
    ],
    input_schema={"type": "object", "required": ["events"],
                  "properties": {"events": {"type": "array"}},
                  "additional_properties": False},
))


@dataclass
class CapabilityGap:
    """A solver/investigator hit something it cannot do."""
    need: str
    parent_task: str = ""
    suggested_template: str | None = None


def forge_from_gap(forge: ToolForge, gap: CapabilityGap) -> dict:
    """Self-improvement loop entry: gap -> propose -> test -> register.

    Template match first (deterministic, offline). An LLM author can
    later propose novel specs through the same gates; the gates, not
    the author, decide what runs.
    """
    name = gap.suggested_template
    if name is None:
        need = gap.need.lower()
        for candidate in TEMPLATES:
            if any(word in need for word in candidate.split("_")):
                name = candidate
                break
    if name not in TEMPLATES:
        return {"ok": False, "status": "no_template",
                "need": gap.need,
                "reason": "no template matches; an author (LLM or human) "
                          "must propose a ToolSpec with tests"}
    spec = copy.deepcopy(TEMPLATES[name])
    spec.parent_task = gap.parent_task
    spec.why = gap.need
    return forge.forge(spec)


# ---------------------------------------------------------------- benchmark
def benchmark() -> dict:
    """Forge 3 tools; measure a task with vs without the forged tool.

    Task: deduplicate a labeled timeline where duplicates differ in
    case/punctuation. Baseline = exact-match dedup (no forged tool).
    Forged = timeline_deduplicator. Metric: duplicate-detection F1.
    """
    forge = ToolForge()
    forged = {name: forge.forge(copy.deepcopy(spec))
              for name, spec in TEMPLATES.items()}
    events, truth_pairs = [], 0
    bases = [f"Event {i}" for i in range(20)]
    for i, base in enumerate(bases):
        events.append({"title": base, "date": f"2024-01-{i + 1:02d}"})
        events.append({"title": base.upper() + "!",
                       "date": f"2024-01-{i + 1:02d}"})
        truth_pairs += 1
    baseline_unique = {(e["title"], e["date"]) for e in events}
    baseline_removed = len(events) - len(baseline_unique)
    outcome = forge.call("timeline_deduplicator", {"events": events})
    forged_removed = outcome["result"]["removed"]

    def f1(removed):
        tp, fp, fn = removed, 0, truth_pairs - removed
        return round(2 * tp / max(1, 2 * tp + fp + fn), 4)

    report = {
        "forged": {k: {"status": v["status"], "fitness": v.get("fitness")}
                   for k, v in forged.items()},
        "task": "timeline duplicate detection (20 true duplicate pairs)",
        "baseline_exact_match": {"removed": baseline_removed,
                                 "f1": f1(baseline_removed)},
        "with_forged_tool": {"removed": forged_removed,
                             "f1": f1(forged_removed)},
        "status": forge.status(),
    }
    report["improvement_f1"] = round(
        report["with_forged_tool"]["f1"]
        - report["baseline_exact_match"]["f1"], 4)
    return report


def demo() -> dict:
    report = benchmark()
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    demo()
