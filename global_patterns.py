#!/usr/bin/env python3
"""Wave 3 global patterns — reimplemented from public open-source ideas.

Inspiration (patterns only, no code copied; see RESEARCH_SOURCES.md):
- Japan / Sakana AI ShinkaEvolve (Apache-2.0): bandit operator-ensemble
  selection, code-novelty rejection sampling, stepping-stone parents.
- Japan / Sakana AI Evolutionary Model Merge: evolve per-coordinate
  merge recipes over weight genomes instead of hand-picking averages.
- China / MetaGPT (MIT): SOP role pipeline — fixed role order, each role
  emits a structured artifact the next role must consume.
- China / AgentScope (Apache-2.0): explicit typed message passing, no
  deep encapsulation — agents communicate only via Msg objects.
- Korea / Differential MAP-Elites (Choi & Togelius, GECCO'21): DE
  operators inside a quality-diversity archive.

Guardrails unchanged: god_first, mental_privacy, honest claims.
Stdlib only.
"""
from __future__ import annotations

import hashlib, math, random
from dataclasses import dataclass, field

# ---------------------------------------------------------- Shinka bandit
class OperatorBanditUCB:
    """UCB1 ensemble selection over mutation operators (ShinkaEvolve)."""
    def __init__(self, operators, exploration=1.0):
        self.operators = list(operators)
        self.exploration = exploration
        self.pulls = {o: 0 for o in self.operators}
        self.reward = {o: 0.0 for o in self.operators}
        self.total = 0

    def choose(self, rng):
        for o in self.operators:            # try each arm once first
            if self.pulls[o] == 0:
                return o
        def ucb(o):
            mean = self.reward[o] / self.pulls[o]
            return mean + self.exploration * math.sqrt(
                math.log(max(2, self.total)) / self.pulls[o])
        return max(self.operators, key=ucb)

    def update(self, op, reward):
        self.pulls[op] += 1
        self.reward[op] += reward
        self.total += 1

def novelty_key(genome, precision=1):
    """Coarse signature; near-duplicates share a key (novelty rejection)."""
    rounded = tuple(round(w, precision) for w in genome)
    return hashlib.sha256(repr(rounded).encode()).hexdigest()[:16]

class NoveltyGate:
    def __init__(self, max_per_key=2):
        self.seen = {}
        self.max_per_key = max_per_key
        self.rejected = 0

    def accept(self, genome):
        k = novelty_key(genome)
        if self.seen.get(k, 0) >= self.max_per_key:
            self.rejected += 1
            return False
        self.seen[k] = self.seen.get(k, 0) + 1
        return True

# ------------------------------------------- evolutionary merge recipes
def merge_genomes(parents, recipe):
    """Per-coordinate weighted merge; recipe[i] = weights over parents."""
    dim = len(parents[0])
    out = []
    for i in range(dim):
        w = recipe[i % len(recipe)]
        s = sum(w) or 1.0
        out.append(sum(wi * p[i] for wi, p in zip(w, parents)) / s)
    return out

def random_recipe(rng, dim, n_parents):
    return [[rng.random() for _ in range(n_parents)] for _ in range(dim)]

# ------------------------------------------------- Differential MAP-Elites
def de_child(rng, target, a, b, c, F=0.7, CR=0.9):
    """DE/rand/1/bin trial vector (Korean Differential MAP-Elites core)."""
    dim = len(target)
    j_rand = rng.randrange(dim)
    child = []
    for i in range(dim):
        mutant = a[i] + F * (b[i] - c[i])
        child.append(mutant if (rng.random() < CR or i == j_rand) else target[i])
    return [max(-3.0, min(3.0, w)) for w in child]

def descriptor(genome):
    sparse = sum(1 for w in genome if abs(w) < 0.25)
    pos = sum(1 for w in genome if w > 0.25)
    return (min(sparse, 3), min(pos, 3))

# ------------------------------------------------------------- MetaGPT SOP
@dataclass
class Role:
    name: str
    produces: str          # artifact kind this role must emit
    consumes: str = ""     # artifact kind it requires ("" = entry role)

@dataclass
class SOPPipeline:
    """Fixed-order role pipeline; artifacts validated at each handoff."""
    roles: list
    artifacts: dict = field(default_factory=dict)

    def run(self, handlers, seed_artifact):
        current_kind, current = "seed", seed_artifact
        for role in self.roles:
            if role.consumes and role.consumes != current_kind:
                raise ValueError(
                    f"{role.name} consumes {role.consumes}, got {current_kind}")
            out = handlers[role.name](current)
            if not isinstance(out, dict) or out.get("kind") != role.produces:
                raise ValueError(f"{role.name} must produce {role.produces}")
            self.artifacts[role.produces] = out
            current_kind, current = role.produces, out
        return current

INVESTIGATOR_SOP = SOPPipeline(roles=[
    Role("collector", "evidence", "seed"),
    Role("verifier", "graded_evidence", "evidence"),
    Role("dossier_writer", "dossier", "graded_evidence"),
    Role("approver", "approved_pack", "dossier"),   # Doug approves; never auto-send
])

# ---------------------------------------------------------- AgentScope Msg
@dataclass
class Msg:
    sender: str
    recipient: str
    kind: str
    content: dict

class MessageBus:
    """Explicit typed message passing; agents never touch each other's state."""
    def __init__(self):
        self.queue = []
        self.log = []

    def send(self, msg: Msg):
        if not isinstance(msg.content, dict):
            raise TypeError("Msg content must be a dict")
        self.queue.append(msg)
        self.log.append((msg.sender, msg.recipient, msg.kind))

    def deliver(self, handlers):
        while self.queue:
            msg = self.queue.pop(0)
            handler = handlers.get(msg.recipient)
            if handler is None:
                raise KeyError(f"no agent {msg.recipient}")
            replies = handler(msg) or []
            for r in replies:
                self.send(r)

# ------------------------------------------------------------ wave3 evolve
def evolve_wave3(task, rng, generations=40, population=60):
    """DE + merge recipes + UCB operator bandit + novelty gate + QD archive."""
    dim = task.dim
    pop = [[rng.uniform(-2, 2) for _ in range(dim)] for _ in range(population)]
    scored = sorted(((task.evaluate(g, "train"), g) for g in pop),
                    reverse=True, key=lambda t: t[0])
    archive = {}
    def archive_add(fit, g):
        d = descriptor(g)
        if d not in archive or fit > archive[d][0]:
            archive[d] = (fit, list(g))
    for fit, g in scored[:20]:
        archive_add(fit, g)

    bandit = OperatorBanditUCB(["de", "merge", "tune", "explore"])
    gate = NoveltyGate()
    best_fit, best = scored[0]

    for _gen in range(generations):
        children = [list(g) for _, g in scored[:8]]          # elites
        # stepping stones: archive members join the parent pool
        pool = [g for _, g in scored[:30]] + [g for _, g in archive.values()]
        attempts = 0
        while len(children) < population and attempts < population * 4:
            attempts += 1
            op = bandit.choose(rng)
            parent = rng.choice(pool)
            if op == "de":
                a, b, c = (rng.choice(pool) for _ in range(3))
                child = de_child(rng, parent, a, b, c)
            elif op == "merge":
                parents = [rng.choice(pool) for _ in range(3)]
                child = merge_genomes(parents, random_recipe(rng, dim, 3))
            elif op == "tune":
                child = [w + rng.gauss(0, 0.2) if rng.random() < 0.6 else w
                         for w in parent]
            else:
                child = list(parent)
                for _ in range(max(1, dim // 3)):
                    child[rng.randrange(dim)] = rng.uniform(-2, 2)
            if not gate.accept(child):
                continue
            fit = task.evaluate(child, "train")
            bandit.update(op, max(0.0, fit - best_fit) + (0.01 if fit > 0.9 else 0))
            archive_add(fit, child)
            children.append(child)
            if fit > best_fit:
                best_fit, best = fit, list(child)
        scored = sorted(((task.evaluate(g, "train"), g) for g in children),
                        reverse=True, key=lambda t: t[0])
        if scored[0][0] > best_fit:
            best_fit, best = scored[0]
    return {"best_train": best_fit, "best": best,
            "held_out": task.evaluate(best, "test"),
            "archive_cells": len(archive),
            "novelty_rejected": gate.rejected,
            "operator_pulls": dict(bandit.pulls)}

def status():
    return {"module": "global_patterns", "wave": 3,
            "patterns": ["shinka_ucb_bandit", "novelty_gate",
                         "evolutionary_merge_recipes",
                         "differential_map_elites", "metagpt_sop",
                         "agentscope_msg_bus"],
            "auto_send": False}
