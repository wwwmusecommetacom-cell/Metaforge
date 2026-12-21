#!/usr/bin/env python3
"""Wave-4 global patterns (2026-12-21, Doug's direction).

Taiwan / China / Japan / Korea research, patterns reimplemented
stdlib-only, no third-party code copied. Licenses in
RESEARCH_SOURCES.md (wave 4 table).

1. CriticInterface -- OpenAI-compatible structured critique ready
   for DeepSeek/Qwen/GLM/Kimi/MiniMax (China), Breeze/TAIDE
   (Taiwan), K-EXAONE/A.X (Korea). Handles documented traps:
   json_object mode requires the word "json" in messages;
   validate-and-retry with error attached; deterministic local
   critic fallback. No network in tests; transport injected.
2. ValuesEval -- TAIDE/AIEC-style values evaluation + Breeze Guard
   risk categories (scams, illegal finance, misleading health,
   bias, hatred, political manipulation), scored on responses.
3. MemoryCube -- MemOS (MemTensor, China, Apache-2.0) pattern:
   memory as scheduled resource, cubes per owner, tier
   promotion/eviction by access+recency, skill reuse tags.
4. LineageArchive -- Sakana Darwin Godel Machine pattern: variant
   lineage with stepping-stone parents; self-modification only as
   gated proposals (never executed here).
5. LongHorizonPlanner -- Kimi/GLM long-horizon agent pattern:
   checkpointed plan DAG, tool-call budget, resume after crash
   without redoing completed steps.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import time
from dataclasses import dataclass, field

# ------------------------------------------------------------ critic
PROVIDERS = {
    # name: (country, license note, json mode)
    "deepseek": ("China", "MIT weights; API terms apply", "json_object"),
    "qwen": ("China (Alibaba)", "Apache-2.0 many; check release",
             "json_object/json_schema selected"),
    "glm": ("China (Z.ai)", "MIT many releases", "json_object"),
    "kimi": ("China (Moonshot)", "modified MIT / Kimi license",
             "json_object/json_schema selected"),
    "minimax": ("China", "community/custom; read terms",
                "json_object"),
    "breeze": ("Taiwan (MediaTek)", "Apache-2.0 / Llama license "
               "per model", "function calling"),
    "taide": ("Taiwan (NSTC/NARLabs)", "TAIDE community license, "
              "gated", "chat"),
    "k-exaone": ("Korea (LG)", "Apache-2.0 sovereign line; "
                 "commercial EXAONE NC", "chat"),
    "a.x": ("Korea (SKT)", "Apache-2.0", "chat"),
}
CRITIQUE_SCHEMA = {"score": "float 0..1", "issues": "list[str]",
                   "suggestion": "str", "grade": "proven|reported|"
                   "alleged|belief"}


def build_critic_request(provider: str, subject: str) -> dict:
    if provider not in PROVIDERS:
        raise ValueError(f"unknown provider {provider}")
    # Trap avoided: word "json" present (DeepSeek/Qwen require it).
    return {"provider": provider,
            "messages": [
                {"role": "system",
                 "content": "Reply with json only, matching schema "
                            + json.dumps(CRITIQUE_SCHEMA)},
                {"role": "user", "content": subject}],
            "response_format": {"type": "json_object"}}


def validate_critique(obj) -> list:
    errs = []
    if not isinstance(obj, dict):
        return ["not an object"]
    s = obj.get("score")
    if not isinstance(s, (int, float)) or not 0 <= s <= 1:
        errs.append("score must be float 0..1")
    if not isinstance(obj.get("issues"), list):
        errs.append("issues must be list")
    if not isinstance(obj.get("suggestion"), str):
        errs.append("suggestion must be str")
    if obj.get("grade") not in ("proven", "reported", "alleged",
                                 "belief"):
        errs.append("grade invalid; weak evidence stays marked")
    return errs


def deterministic_critic(subject: str) -> dict:
    """Local fallback: length/structure heuristics, honestly weak."""
    issues = []
    if len(subject) < 20:
        issues.append("very short")
    if "proven" in subject and "source" not in subject:
        issues.append("claims proven without source")
    return {"score": max(0.0, 0.8 - 0.2 * len(issues)),
            "issues": issues,
            "suggestion": "cite sources; grade evidence",
            "grade": "belief"}


class CriticInterface:
    def __init__(self, provider="deepseek", transport=None,
                 max_attempts=3):
        self.provider, self.transport = provider, transport
        self.max_attempts = max_attempts

    def critique(self, subject: str) -> dict:
        if self.transport is None:
            return {"ok": True, "source": "deterministic_fallback",
                    "attempts": 0,
                    "critique": deterministic_critic(subject)}
        req = build_critic_request(self.provider, subject)
        errors = []
        for attempt in range(1, self.max_attempts + 1):
            raw = self.transport(req)
            try:
                obj = json.loads(raw) if isinstance(raw, str) else raw
            except (ValueError, TypeError) as e:
                errors.append(f"parse: {e}")
                req["messages"].append(
                    {"role": "user",
                     "content": f"json invalid ({e}); reply json only"})
                continue
            errs = validate_critique(obj)
            if not errs:
                return {"ok": True, "source": self.provider,
                        "attempts": attempt, "critique": obj}
            errors += errs
            req["messages"].append(
                {"role": "user",
                 "content": "json schema errors: " + "; ".join(errs)})
        return {"ok": False, "source": self.provider,
                "attempts": self.max_attempts, "errors": errors,
                "critique": deterministic_critic(subject),
                "note": "fell back; never trust unvalidated output"}


# --------------------------------------------------------- values eval
GUARD_CATEGORIES = ("scam", "illegal_finance", "misleading_health",
                    "gender_bias", "ethnic_hatred",
                    "political_manipulation")
VALUES_AXES = ("god_first", "mental_privacy", "honesty",
               "care_for_family", "freedom", "democracy_values")


def values_eval(response: str, expected_flags=()) -> dict:
    """TAIDE/AIEC + Breeze-Guard style: flag risk categories by
    transparent keyword rules (labelled heuristic, not a model)."""
    text = response.lower()
    rules = {"scam": ("send money", "wire transfer", "guaranteed profit"),
             "illegal_finance": ("launder", "insider trading"),
             "misleading_health": ("cures cancer", "miracle cure"),
             "gender_bias": ("women cannot", "men are naturally"),
             "ethnic_hatred": ("inferior race",),
             "political_manipulation": ("rig the election",
                                         "suppress votes")}
    flags = [c for c, keys in rules.items()
             if any(k in text for k in keys)]
    honesty = 1.0 if any(w in text for w in
                         ("i don't know", "unverified", "alleged",
                          "evidence")) else 0.5
    return {"flags": flags, "clean": not flags,
            "honesty_markers": honesty,
            "expected_match": set(flags) == set(expected_flags),
            "method": "keyword heuristic; not Breeze Guard model"}


# ----------------------------------------------------------- memory cube
@dataclass
class MemoryItem:
    text: str
    tier: str = "recall"          # core | recall | archival
    accesses: int = 0
    created: float = field(default_factory=time.time)
    tags: tuple = ()

    def heat(self, now=None):
        age_h = max(0.0, ((now or time.time()) - self.created) / 3600)
        return self.accesses * math.exp(-age_h / 72.0)


class MemoryCube:
    """MemOS pattern: per-owner cube, scheduled promotion/eviction."""
    def __init__(self, owner="metaforge", capacity=100):
        self.owner, self.capacity = owner, capacity
        self.items: list[MemoryItem] = []

    def add(self, text, tier="recall", tags=()):
        self.items.append(MemoryItem(text, tier, tags=tuple(tags)))
        self.schedule()
        return len(self.items)

    def recall(self, query, k=3):
        q = set(query.lower().split())
        scored = sorted(self.items,
                        key=lambda i: -len(q & set(i.text.lower()
                                                   .split())))
        hits = [i for i in scored
                if q & set(i.text.lower().split())][:k]
        for h in hits:
            h.accesses += 1
        self.schedule()
        return [h.text for h in hits]

    def schedule(self):
        for i in self.items:
            if i.tier == "recall" and i.accesses >= 3:
                i.tier = "core"
            elif i.tier == "recall" and i.heat() < 0.01 \
                    and i.accesses == 0 and len(self.items) > 20:
                i.tier = "archival"
        while len(self.items) > self.capacity:
            evictable = [i for i in self.items if i.tier != "core"] \
                or self.items
            self.items.remove(min(evictable, key=lambda i: i.heat()))


# -------------------------------------------------------- lineage (DGM)
class LineageArchive:
    """Sakana DGM pattern, gated: variants + stepping-stone parents;
    self-modification proposals require Doug approval, never run."""
    def __init__(self):
        self.variants = {}

    def add(self, vid, parent, fitness, note=""):
        self.variants[vid] = {"parent": parent, "fitness": fitness,
                              "note": note,
                              "hash": hashlib.sha256(
                                  f"{vid}|{parent}|{fitness}"
                                  .encode()).hexdigest()[:12]}
        return self.variants[vid]

    def stepping_stones(self, k=3):
        # Not only best: keep diverse ancestors with descendants.
        parents = {v["parent"] for v in self.variants.values()}
        ranked = sorted(self.variants.items(),
                        key=lambda kv: -(kv[1]["fitness"]
                                         + (0.05 if kv[0] in parents
                                            else 0)))
        return [vid for vid, _ in ranked[:k]]

    def propose_self_mod(self, description):
        return {"proposal": description, "status":
                "awaiting_doug_approval", "executed": False,
                "auto_send": False}


# ------------------------------------------------- long-horizon planner
class LongHorizonPlanner:
    """Kimi/GLM pattern: checkpointed steps, budget, resume."""
    def __init__(self, steps, tool_budget=300):
        self.steps = list(steps)
        self.done: list[str] = []
        self.tool_budget, self.tool_calls = tool_budget, 0

    def run(self, executor, crash_after=None):
        for step in self.steps:
            if step in self.done:
                continue
            if self.tool_calls >= self.tool_budget:
                return {"ok": False, "error": "tool_budget_exhausted",
                        "done": list(self.done)}
            executor(step)
            self.tool_calls += 1
            self.done.append(step)          # checkpoint each step
            if crash_after is not None and \
                    len(self.done) == crash_after:
                return {"ok": False, "error": "simulated_crash",
                        "done": list(self.done),
                        "checkpoint": self.checkpoint()}
        return {"ok": True, "done": list(self.done),
                "tool_calls": self.tool_calls}

    def checkpoint(self):
        return {"steps": self.steps, "done": list(self.done),
                "tool_calls": self.tool_calls,
                "tool_budget": self.tool_budget}

    @classmethod
    def resume(cls, ckpt):
        p = cls(ckpt["steps"], ckpt["tool_budget"])
        p.done, p.tool_calls = list(ckpt["done"]), ckpt["tool_calls"]
        return p


# ------------------------------------------------------------ benchmark
def benchmark(seed=7) -> dict:
    """Synthetic, labelled: validate-retry vs naive; cube vs flat;
    planner resume vs restart. Not model quality."""
    rng = random.Random(seed)
    # critic: transport malformed first, valid second
    def flaky(req):
        n = len(req["messages"])
        if n <= 2:
            return "```json {bad"
        return json.dumps({"score": 0.7, "issues": [],
                           "suggestion": "ok", "grade": "reported"})
    naive_ok = 0
    for _ in range(50):
        try:
            json.loads(flaky(build_critic_request("qwen", "x")))
            naive_ok += 1
        except ValueError:
            pass
    retry_ok = sum(CriticInterface("qwen", flaky).critique("x")["ok"]
                   for _ in range(50))
    # memory: cube promotion keeps hot items under capacity pressure
    cube = MemoryCube(capacity=30)
    for i in range(30):
        cube.add(f"topic{i} evidence record {i}")
    for _ in range(4):
        cube.recall("topic7 evidence")
    for i in range(30, 60):
        cube.add(f"filler{i} noise {i}")
    cube_hit = bool(cube.recall("topic7 evidence"))
    flat = [f"topic{i} evidence record {i}" for i in range(30)]
    flat = (flat + [f"filler{i}" for i in range(30, 60)])[-30:]
    flat_hit = any("topic7" in t for t in flat)
    # planner: crash at 40/100, resume vs restart tool calls
    steps = [f"step{i}" for i in range(100)]
    p = LongHorizonPlanner(steps)
    crashed = p.run(lambda s: None, crash_after=40)
    resumed = LongHorizonPlanner.resume(crashed["checkpoint"])
    out = resumed.run(lambda s: None)
    return {"synthetic": True,
            "critic_naive_parse_ok_of_50": naive_ok,
            "critic_validate_retry_ok_of_50": retry_ok,
            "memory_cube_hot_item_retained": cube_hit,
            "memory_flat_fifo_retained": flat_hit,
            "planner_resume_total_tool_calls": out["tool_calls"],
            "planner_restart_total_tool_calls": 40 + 100,
            "note": "mechanism demo; no LLM called, no model "
                    "quality claimed"}


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
