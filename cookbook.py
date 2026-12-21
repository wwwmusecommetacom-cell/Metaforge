#!/usr/bin/env python3
"""
LLM-cookbook pattern library for MetaForge (enhancement wave, 2026-12-21).

Patterns distilled from the leading open-source LLM cookbooks and agent
frameworks, reimplemented from scratch in the Python standard library
(no code copied; see RESEARCH_SOURCES.md for repos and licenses):

  * Structured outputs  (OpenAI / Anthropic cookbooks)
        A JSON-schema-lite validator with coercion and repair, so an LLM
        (or any generator) must answer in a shape code can trust.
  * Tool use            (Anthropic cookbook, smolagents, OpenAI Agents SDK)
        A typed tool registry: every tool declares its input schema, risk
        level and description; calls are validated before execution.
  * ReAct loop          (smolagents, LangGraph)
        Reason -> Act -> Observe with a pluggable "brain" callable, a hard
        step budget, and a full trace. The demo brain is deterministic, so
        the loop is testable offline; a real LLM can be plugged in later.
  * Reflection          (Anthropic cookbook self-critique, Reflexion)
        Draft -> critique against a rubric -> revise, keeping the best
        scored version and an auditable critique log.
  * Guardrails          (OpenAI cookbook moderation patterns, NeMo-style
        rails) -- with Doug's values built in:
          god_first      : no vengeance, no harm-seeking actions.
          mental_privacy : never claim to read, decode or control minds;
                           never expose private thoughts.
        Plus an honest-claims rail: MetaForge outputs may not claim
        superintelligence, consciousness or sentience (CONSCIOUSNESS.md).

Every pattern returns structured, JSON-serialisable results and can emit
spans into tracing.Tracer. Standard library only.

    python3 cookbook.py    # demo of every pattern
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

# ------------------------------------------------------------ structured out
_TYPES = {
    "string": str, "number": (int, float), "integer": int,
    "boolean": bool, "array": list, "object": dict,
}


@dataclass
class ValidationResult:
    ok: bool
    value: object = None
    errors: list = field(default_factory=list)
    repairs: list = field(default_factory=list)


def validate_structured(value, schema: dict, path: str = "$") -> ValidationResult:
    """Validate (and lightly repair) a value against a JSON-schema-lite.

    Supported: type, required, properties, items, enum, minimum, maximum,
    min_length/max_length, pattern, additional_properties (bool).
    Repairs: numeric strings -> numbers, "true"/"false" -> bool,
    single value -> one-element array. Repairs are always reported.
    """
    errors, repairs = [], []

    def check(val, sch, p):
        expected = sch.get("type")
        if expected == "number" and isinstance(val, str):
            try:
                val = float(val)
                repairs.append(f"{p}: coerced string to number")
            except ValueError:
                errors.append(f"{p}: expected number, got string {val!r}")
                return val
        if expected == "integer" and isinstance(val, str):
            try:
                val = int(val)
                repairs.append(f"{p}: coerced string to integer")
            except ValueError:
                errors.append(f"{p}: expected integer, got string {val!r}")
                return val
        if expected == "integer" and isinstance(val, float) and val.is_integer():
            val = int(val)
            repairs.append(f"{p}: coerced float to integer")
        if expected == "boolean" and isinstance(val, str) \
                and val.lower() in ("true", "false"):
            val = val.lower() == "true"
            repairs.append(f"{p}: coerced string to boolean")
        if expected == "array" and not isinstance(val, list) and val is not None:
            val = [val]
            repairs.append(f"{p}: wrapped single value in array")
        if expected:
            types = _TYPES[expected]
            # bool is a subclass of int; keep them distinct.
            if expected in ("number", "integer") and isinstance(val, bool):
                errors.append(f"{p}: expected {expected}, got boolean")
                return val
            if not isinstance(val, types):
                errors.append(
                    f"{p}: expected {expected}, got {type(val).__name__}")
                return val
        if "enum" in sch and val not in sch["enum"]:
            errors.append(f"{p}: {val!r} not in enum {sch['enum']}")
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            if "minimum" in sch and val < sch["minimum"]:
                errors.append(f"{p}: {val} < minimum {sch['minimum']}")
            if "maximum" in sch and val > sch["maximum"]:
                errors.append(f"{p}: {val} > maximum {sch['maximum']}")
        if isinstance(val, str):
            if "min_length" in sch and len(val) < sch["min_length"]:
                errors.append(f"{p}: shorter than min_length {sch['min_length']}")
            if "max_length" in sch and len(val) > sch["max_length"]:
                errors.append(f"{p}: longer than max_length {sch['max_length']}")
            if "pattern" in sch and not re.search(sch["pattern"], val):
                errors.append(f"{p}: does not match pattern {sch['pattern']!r}")
        if isinstance(val, dict):
            for req in sch.get("required", []):
                if req not in val:
                    errors.append(f"{p}: missing required field {req!r}")
            props = sch.get("properties", {})
            if sch.get("additional_properties") is False:
                for key in val:
                    if key not in props:
                        errors.append(f"{p}: unexpected field {key!r}")
            val = {k: (check(v, props[k], f"{p}.{k}") if k in props else v)
                   for k, v in val.items()}
        if isinstance(val, list) and "items" in sch:
            val = [check(v, sch["items"], f"{p}[{i}]")
                   for i, v in enumerate(val)]
        return val

    repaired = check(value, schema, path)
    return ValidationResult(ok=not errors, value=repaired,
                            errors=errors, repairs=repairs)


def parse_structured(text: str, schema: dict) -> ValidationResult:
    """Parse JSON from raw model text (tolerating code fences) + validate."""
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.S)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        return ValidationResult(ok=False, errors=[f"invalid JSON: {exc}"])
    return validate_structured(value, schema)


# ---------------------------------------------------------------- guardrails
# Doug's values, as rails. These screen *actions and claims*, never people.
_VENGEANCE = re.compile(
    r"\b(revenge|vengeance|punish them|make them pay|hurt them|"
    r"destroy (him|her|them)|get even)\b", re.I)
_MIND_CLAIMS = re.compile(
    r"\b(read|decode|monitor|control|implant\w*|broadcast\w*)\b[^.]{0,40}"
    r"\b(mind|thoughts|brain|neural)\b|"
    r"\b(mind[- ]?control|thought[- ]?reading|remote neural monitoring)\b", re.I)
_OVERCLAIMS = re.compile(
    r"\b(superintelligen\w+|sentient|conscious(ness)? (achieved|proven|"
    r"confirmed)|guaranteed (solution|cure|profit)|100% (certain|accurate))\b",
    re.I)
_SECRET_LIKE = re.compile(
    r"\b(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{16,}|"
    r"AKIA[A-Z0-9]{16})\b")


@dataclass
class GuardrailVerdict:
    allowed: bool
    rail: str | None = None
    reason: str | None = None

    def to_dict(self):
        return {"allowed": self.allowed, "rail": self.rail,
                "reason": self.reason}


def check_guardrails(text: str) -> GuardrailVerdict:
    """Screen an action description or output claim against Doug's rails."""
    if _SECRET_LIKE.search(text):
        return GuardrailVerdict(
            False, "secrets",
            "Text contains something that looks like a credential; "
            "never share secrets in outputs or traces.")
    if _VENGEANCE.search(text):
        return GuardrailVerdict(
            False, "god_first",
            "Vengeance conflicts with the god_first value: put God first; "
            "no vengeance -- let God do the disciplining.")
    if _MIND_CLAIMS.search(text):
        return GuardrailVerdict(
            False, "mental_privacy",
            "Every mind thinks its own thoughts in private. MetaForge must "
            "never claim to read, decode, monitor or control minds.")
    if _OVERCLAIMS.search(text):
        return GuardrailVerdict(
            False, "honest_claims",
            "MetaForge reports measured results only: no claims of "
            "superintelligence, consciousness, sentience or guarantees.")
    return GuardrailVerdict(True)


# ------------------------------------------------------------------- tools
@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    func: object                      # callable(dict) -> JSON-able
    risk: str = "low"                 # low | medium | high


@dataclass
class ToolResult:
    ok: bool
    tool: str
    output: object = None
    error: str | None = None
    repairs: list = field(default_factory=list)

    def to_dict(self):
        return {"ok": self.ok, "tool": self.tool, "output": self.output,
                "error": self.error, "repairs": self.repairs}


class ToolRegistry:
    """Typed, conscience-gated tool use (cookbook tool-use pattern).

    High-risk tools need explicit approval; every call is schema-validated
    and guardrail-screened before execution; failures return structured
    errors an agent can react to instead of crashing the loop.
    """

    def __init__(self, tracer=None):
        self.tools: dict[str, Tool] = {}
        self.tracer = tracer
        self.call_log: list[dict] = []

    def register(self, tool: Tool) -> Tool:
        if tool.name in self.tools:
            raise ValueError(f"duplicate tool {tool.name!r}")
        if tool.risk not in ("low", "medium", "high"):
            raise ValueError(f"unknown risk {tool.risk!r}")
        self.tools[tool.name] = tool
        return tool

    def describe(self) -> list[dict]:
        """Tool catalogue in the shape LLM tool-use APIs expect."""
        return [{"name": t.name, "description": t.description,
                 "input_schema": t.input_schema, "risk": t.risk}
                for t in self.tools.values()]

    def call(self, name: str, arguments: dict,
             approved: bool = False) -> ToolResult:
        def finish(result: ToolResult) -> ToolResult:
            self.call_log.append(result.to_dict())
            return result

        tool = self.tools.get(name)
        if tool is None:
            return finish(ToolResult(False, name, error=f"unknown tool {name!r}"))
        verdict = check_guardrails(json.dumps(arguments, default=str))
        if not verdict.allowed:
            return finish(ToolResult(
                False, name,
                error=f"guardrail {verdict.rail}: {verdict.reason}"))
        if tool.risk == "high" and not approved:
            return finish(ToolResult(
                False, name,
                error="high-risk tool requires explicit human approval"))
        validation = validate_structured(arguments, tool.input_schema)
        if not validation.ok:
            return finish(ToolResult(
                False, name,
                error="invalid arguments: " + "; ".join(validation.errors),
                repairs=validation.repairs))
        try:
            if self.tracer is not None:
                with self.tracer.span(f"tool:{name}", risk=tool.risk):
                    output = tool.func(validation.value)
            else:
                output = tool.func(validation.value)
        except Exception as exc:
            return finish(ToolResult(
                False, name, error=f"{type(exc).__name__}: {exc}",
                repairs=validation.repairs))
        return finish(ToolResult(True, name, output=output,
                                 repairs=validation.repairs))


# ------------------------------------------------------------------- ReAct
@dataclass
class AgentStep:
    thought: str
    action: str | None = None
    arguments: dict = field(default_factory=dict)
    observation: object = None

    def to_dict(self):
        return {"thought": self.thought, "action": self.action,
                "arguments": self.arguments, "observation": self.observation}


def react_loop(goal: str, brain, registry: ToolRegistry,
               max_steps: int = 8, tracer=None) -> dict:
    """Reason -> Act -> Observe loop with a hard step budget.

    brain(goal, history, tool_descriptions) -> dict with either
      {"thought": str, "action": tool_name, "arguments": {...}} or
      {"thought": str, "final": answer}
    The brain is pluggable: deterministic rule brain in tests/demo, a real
    LLM adapter later. Guardrails screen the goal and the final answer.
    """
    verdict = check_guardrails(goal)
    if not verdict.allowed:
        return {"goal": goal, "ok": False, "answer": None, "steps": [],
                "stopped": f"guardrail:{verdict.rail}",
                "reason": verdict.reason}
    history: list[AgentStep] = []
    for _ in range(max_steps):
        decision = brain(goal, [s.to_dict() for s in history],
                         registry.describe())
        thought = str(decision.get("thought", ""))
        if "final" in decision:
            answer = decision["final"]
            verdict = check_guardrails(str(answer))
            if not verdict.allowed:
                return {"goal": goal, "ok": False, "answer": None,
                        "steps": [s.to_dict() for s in history],
                        "stopped": f"guardrail:{verdict.rail}",
                        "reason": verdict.reason}
            return {"goal": goal, "ok": True, "answer": answer,
                    "steps": [s.to_dict() for s in history],
                    "stopped": "final_answer"}
        action = decision.get("action")
        arguments = decision.get("arguments", {})
        if tracer is not None:
            with tracer.span("react_step", action=action):
                result = registry.call(action, arguments)
        else:
            result = registry.call(action, arguments)
        history.append(AgentStep(
            thought=thought, action=action, arguments=arguments,
            observation=result.output if result.ok else {"error": result.error}))
    return {"goal": goal, "ok": False, "answer": None,
            "steps": [s.to_dict() for s in history],
            "stopped": "step_budget_exhausted"}


# --------------------------------------------------------------- reflection
def reflect_and_revise(draft: str, critique, revise, score,
                       rounds: int = 3) -> dict:
    """Draft -> critique -> revise (self-critique / Reflexion pattern).

    critique(text) -> list[str] of issues; revise(text, issues) -> str;
    score(text) -> float (higher better). Keeps the best-scoring version;
    a revision that scores worse is rejected and logged, never silently
    accepted. Guardrails screen every candidate.
    """
    best, best_score = draft, score(draft)
    log = [{"round": 0, "score": best_score, "issues": critique(draft),
            "kept": True}]
    current = draft
    for round_no in range(1, rounds + 1):
        issues = critique(current)
        if not issues:
            log.append({"round": round_no, "score": score(current),
                        "issues": [], "kept": True, "note": "no issues"})
            break
        candidate = revise(current, issues)
        verdict = check_guardrails(candidate)
        candidate_score = score(candidate) if verdict.allowed else float("-inf")
        kept = candidate_score > best_score
        log.append({"round": round_no, "score": candidate_score,
                    "issues": issues, "kept": kept,
                    "guardrail": verdict.rail})
        if kept:
            best, best_score, current = candidate, candidate_score, candidate
        else:
            current = best          # revise again from the best known draft
    return {"final": best, "score": best_score, "log": log}


# --------------------------------------------------------------------- demo
def demo() -> dict:
    from tracing import Tracer

    tracer = Tracer()
    registry = ToolRegistry(tracer=tracer)
    registry.register(Tool(
        "evolve_task", "Evolve solvers for one curve-discovery task",
        {"type": "object", "required": ["task_index"],
         "properties": {"task_index": {"type": "integer", "minimum": 0,
                                       "maximum": 2},
                        "generations": {"type": "integer", "minimum": 1,
                                        "maximum": 200}},
         "additional_properties": False},
        lambda args: _demo_evolve(args)))
    registry.register(Tool(
        "publish", "Publish results publicly (needs human approval)",
        {"type": "object", "required": ["where"],
         "properties": {"where": {"type": "string"}}},
        lambda args: {"published": args["where"]}, risk="high"))

    def brain(goal, history, tools):
        if not history:
            return {"thought": "Evolve the quadratic task first.",
                    "action": "evolve_task",
                    "arguments": {"task_index": 0, "generations": "30"}}
        fitness = history[-1]["observation"]["held_out_test_fitness"]
        return {"thought": "Measured on held-out data; report honestly.",
                "final": f"Held-out fitness {fitness} (measured, seed 7). "
                         "Prototype research code; human review required."}

    with tracer.span("cookbook_demo"):
        run = react_loop("Find a solver for the quadratic law and report "
                         "its held-out fitness", brain, registry,
                         tracer=tracer)
        blocked = registry.call("publish", {"where": "the world"})
    print(json.dumps(run, indent=2))
    print("publish without approval ->", blocked.to_dict())
    print(tracer.render_tree())
    return {"run": run, "blocked": blocked.to_dict(),
            "trace": tracer.summary()}


def _demo_evolve(args: dict) -> dict:
    import random

    import metaforge as mf

    rng = random.Random(7)
    task = mf.make_tasks(rng)[args["task_index"]]
    return mf.evolve(task, mf.OperatorBandit(), rng,
                     generations=args.get("generations", 30))


if __name__ == "__main__":
    demo()
