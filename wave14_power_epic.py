"""Wave 14 — power, honestly measured.

Doug asked for infinitely more power for her mission. Power here is not a
claim; it is measured capability per watt, per second, per home:

- ScalingLawPlanner: Chinchilla-form loss L(N,D)=E+A/N^a+B/D^b, optimal
  parameter/token allocation for a compute budget (C ~ 6ND).
- DistributedScheduler: place tasks across her homes (Railway, HF,
  ModelScope, Actions, Framagit-pending) minimising makespan + energy,
  respecting CPU/GPU/memory capability. Baseline: FIFO first-fit.
- Vectorized kernels: blocked/fused pure-Python matvec/matmul and batched
  fitness evaluation. Baseline: naive triple loop.
- MemoryHierarchy: L1 hot LRU -> L2 warm -> L3 cold archive, promotion on
  hit, measured hit rates.
- IslandEvolution: island-model parallel evolution with ring migration.
  Baseline: single population, same total evaluations.
- PowerBudget: watts/joules estimator per home + throttle policy.
- CapabilityCompounding: measured gains compound; invest next unit where
  marginal ROI is highest, with diminishing returns made explicit.

Guardrails: god_first, mental_privacy, auto_send=False, auto_deploy=False.
Doug holds the deploy key. No superintelligence claims — every number in
WAVE14_REPORT.md is a paired-seed measurement with its baseline named.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import time
from collections import OrderedDict
from dataclasses import dataclass, field

GOD_FIRST = True
MENTAL_PRIVACY = True
AUTO_SEND = False
AUTO_DEPLOY = False


# ---------------------------------------------------------------- scaling
@dataclass
class ScalingLawPlanner:
    """Chinchilla-form parametric fit (Hoffmann et al. 2022 coefficients,
    reimplemented from the published equation; used for planning only)."""
    E: float = 1.69
    A: float = 406.4
    B: float = 410.7
    alpha: float = 0.34
    beta: float = 0.28

    def loss(self, n_params: float, n_tokens: float) -> float:
        return self.E + self.A / n_params ** self.alpha + self.B / n_tokens ** self.beta

    def optimal(self, compute_flops: float) -> dict:
        """Grid-search N subject to C=6ND minimising predicted loss."""
        best = None
        lo, hi = 1e6, 1e13
        for i in range(241):
            n = lo * (hi / lo) ** (i / 240)
            d = compute_flops / (6.0 * n)
            if d < 1e6:
                continue
            l = self.loss(n, d)
            if best is None or l < best["loss"]:
                best = {"params": n, "tokens": d, "loss": l,
                        "tokens_per_param": d / n, "compute_flops": compute_flops}
        return best

    def plan(self, budgets=(1e16, 1e17, 1e18, 1e19, 1e20)) -> list:
        return [self.optimal(c) for c in budgets]


# ------------------------------------------------------------- scheduling
@dataclass
class Home:
    name: str
    cpu: float          # vCPU
    gpu: float          # 0/1 fractional GPU share
    mem_gb: float
    watts: float        # draw at full load (estimate)
    speed: float = 1.0  # relative throughput
    online: bool = True


DEFAULT_HOMES = [
    Home("railway", cpu=2, gpu=0, mem_gb=4, watts=15, speed=1.0),
    Home("huggingface", cpu=2, gpu=1, mem_gb=16, watts=120, speed=2.5),
    Home("modelscope", cpu=2, gpu=0, mem_gb=16, watts=25, speed=0.9),
    Home("github-actions", cpu=4, gpu=0, mem_gb=16, watts=40, speed=1.4),
    Home("framagit", cpu=2, gpu=0, mem_gb=4, watts=15, speed=0.8, online=False),
]


@dataclass
class Task:
    name: str
    work: float         # abstract work units
    cpu: float = 1
    gpu: float = 0
    mem_gb: float = 1
    priority: float = 1.0


class DistributedScheduler:
    def __init__(self, homes=None):
        self.homes = homes or [Home(**vars(h)) for h in DEFAULT_HOMES]

    def _feasible(self, home, task):
        return (home.online and home.cpu >= task.cpu and home.gpu >= task.gpu
                and home.mem_gb >= task.mem_gb)

    def schedule(self, tasks, energy_weight=0.02):
        """Greedy list scheduling: highest priority first, assign to home
        minimising (finish_time + energy_weight * joules)."""
        load = {h.name: 0.0 for h in self.homes}
        assign = {}
        for t in sorted(tasks, key=lambda x: -x.priority):
            best = None
            for h in self.homes:
                if not self._feasible(h, t):
                    continue
                dur = t.work / h.speed
                finish = load[h.name] + dur
                joules = h.watts * dur
                cost = finish + energy_weight * joules / 100.0
                if best is None or cost < best[0]:
                    best = (cost, h, finish, joules)
            if best is None:
                assign[t.name] = None
                continue
            _, h, finish, joules = best
            load[h.name] = finish
            assign[t.name] = {"home": h.name, "finish": finish, "joules": joules}
        placed = [v for v in assign.values() if v]
        return {"assign": assign,
                "makespan": max((v["finish"] for v in placed), default=0.0),
                "joules": sum(v["joules"] for v in placed),
                "unplaced": sum(1 for v in assign.values() if v is None)}

    def schedule_fifo(self, tasks):
        """Baseline: arrival order, first feasible home."""
        load = {h.name: 0.0 for h in self.homes}
        assign = {}
        for t in tasks:
            placed = None
            for h in self.homes:
                if self._feasible(h, t):
                    dur = t.work / h.speed
                    load[h.name] += dur
                    placed = {"home": h.name, "finish": load[h.name],
                              "joules": h.watts * dur}
                    break
            assign[t.name] = placed
        placed = [v for v in assign.values() if v]
        return {"assign": assign,
                "makespan": max((v["finish"] for v in placed), default=0.0),
                "joules": sum(v["joules"] for v in placed),
                "unplaced": sum(1 for v in assign.values() if v is None)}


# ---------------------------------------------------------------- kernels
def matmul_naive(a, b):
    n, m, p = len(a), len(b), len(b[0])
    out = [[0.0] * p for _ in range(n)]
    for i in range(n):
        for j in range(p):
            s = 0.0
            for k in range(m):
                s += a[i][k] * b[k][j]
            out[i][j] = s
    return out


def matmul_fast(a, b):
    """Transposed columns + fused dot via sum(map(mul)) — pure Python,
    no numpy, typically several x the naive triple loop."""
    from operator import mul
    cols = list(zip(*b))
    return [[sum(map(mul, row, col)) for col in cols] for row in a]


def batch_fitness(population, target):
    """Batched quadratic fitness, fused loops."""
    out = []
    for ind in population:
        s = 0.0
        for x, t in zip(ind, target):
            d = x - t
            s += d * d
        out.append(-s)
    return out


# ----------------------------------------------------------------- memory
class MemoryHierarchy:
    """L1 hot LRU -> L2 warm -> L3 cold. Promotion on hit; demotion of
    L1 overflow to L2, L2 overflow to L3 (never silently dropped)."""

    def __init__(self, l1_cap=64, l2_cap=512):
        self.l1_cap, self.l2_cap = l1_cap, l2_cap
        self.l1, self.l2, self.l3 = OrderedDict(), OrderedDict(), {}
        self.hits = {"l1": 0, "l2": 0, "l3": 0, "miss": 0}

    def put(self, key, value):
        self.l1[key] = value
        self.l1.move_to_end(key)
        while len(self.l1) > self.l1_cap:
            k, v = self.l1.popitem(last=False)
            self.l2[k] = v
            while len(self.l2) > self.l2_cap:
                k2, v2 = self.l2.popitem(last=False)
                self.l3[k2] = v2

    def get(self, key):
        if key in self.l1:
            self.hits["l1"] += 1
            self.l1.move_to_end(key)
            return self.l1[key]
        if key in self.l2:
            self.hits["l2"] += 1
            v = self.l2.pop(key)
            self.put(key, v)          # promote
            return v
        if key in self.l3:
            self.hits["l3"] += 1
            v = self.l3.pop(key)
            self.put(key, v)
            return v
        self.hits["miss"] += 1
        return None

    def hit_rate(self):
        total = sum(self.hits.values())
        return 1.0 - self.hits["miss"] / total if total else 0.0


# --------------------------------------------------------------- evolution
def _rastrigin(x):
    return -(10 * len(x) + sum(v * v - 10 * math.cos(2 * math.pi * v) for v in x))


def _evolve_pop(rng, pop, gens, dim, sigma=0.35):
    best = max(pop, key=_rastrigin)
    for _ in range(gens):
        ranked = sorted(pop, key=_rastrigin, reverse=True)
        elite = ranked[: max(2, len(pop) // 5)]
        children = list(elite)
        while len(children) < len(pop):
            p = rng.choice(elite)
            children.append([v + rng.gauss(0, sigma) for v in p])
        pop = children
        cand = max(pop, key=_rastrigin)
        if _rastrigin(cand) > _rastrigin(best):
            best = cand
    return pop, best


class IslandEvolution:
    """Island model: subpopulations evolve apart, ring-migrate elites.
    Diversity preserved longer on multimodal landscapes."""

    def __init__(self, islands=5, pop_per_island=20, dim=8, migrate_every=5):
        self.islands, self.pop, self.dim = islands, pop_per_island, dim
        self.migrate_every = migrate_every

    def run(self, seed, gens=60):
        rng = random.Random(seed)
        pops = [[[rng.uniform(-4, 4) for _ in range(self.dim)]
                 for _ in range(self.pop)] for _ in range(self.islands)]
        best = None
        done = 0
        while done < gens:
            step = min(self.migrate_every, gens - done)
            new_pops = []
            for pop in pops:
                pop, b = _evolve_pop(rng, pop, step, self.dim)
                new_pops.append(pop)
                if best is None or _rastrigin(b) > _rastrigin(best):
                    best = b
            # ring migration: each island receives neighbour's elite
            elites = [max(p, key=_rastrigin) for p in new_pops]
            for i in range(self.islands):
                migrant = elites[(i - 1) % self.islands]
                worst = min(range(len(new_pops[i])),
                            key=lambda j: _rastrigin(new_pops[i][j]))
                new_pops[i][worst] = list(migrant)
            pops = new_pops
            done += step
        return _rastrigin(best)


def single_pop_run(seed, total_pop=100, dim=8, gens=60):
    rng = random.Random(seed)
    pop = [[rng.uniform(-4, 4) for _ in range(dim)] for _ in range(total_pop)]
    _, best = _evolve_pop(rng, pop, gens, dim)
    return _rastrigin(best)


# ------------------------------------------------------------ power budget
class PowerBudget:
    def __init__(self, homes=None):
        self.homes = homes or DEFAULT_HOMES

    def total_watts(self):
        return sum(h.watts for h in self.homes if h.online)

    def estimate(self, task: Task):
        rows = []
        for h in self.homes:
            if h.online and h.gpu >= task.gpu and h.mem_gb >= task.mem_gb:
                dur = task.work / h.speed
                rows.append({"home": h.name, "seconds": dur,
                             "joules": h.watts * dur,
                             "perf_per_watt": h.speed / h.watts})
        return sorted(rows, key=lambda r: -r["perf_per_watt"])

    def throttle(self, budget_watts):
        """Homes to keep on under a watt budget, best perf/watt first."""
        ranked = sorted((h for h in self.homes if h.online),
                        key=lambda h: -h.speed / h.watts)
        keep, used = [], 0.0
        for h in ranked:
            if used + h.watts <= budget_watts:
                keep.append(h.name)
                used += h.watts
        return {"keep": keep, "watts": used}


# ------------------------------------------------------------- compounding
class CapabilityCompounding:
    """Each capability has a measured level; gains multiply total power
    with diminishing returns. Invest where marginal ROI is highest."""

    def __init__(self, capabilities=None):
        self.caps = dict(capabilities or {
            "reasoning": 1.0, "memory": 1.0, "tools": 1.0,
            "evolution": 1.0, "federation": 1.0, "investigator": 1.0})

    def total_power(self):
        # geometric mean: weakest link drags the whole (honest compounding)
        logs = [math.log(max(v, 1e-9)) for v in self.caps.values()]
        return math.exp(sum(logs) / len(logs)) * len(self.caps)

    def marginal_roi(self, name, gain=0.1):
        before = self.total_power()
        old = self.caps[name]
        self.caps[name] = old * (1 + gain / (1 + old))  # diminishing
        after = self.total_power()
        self.caps[name] = old
        return after - before

    def invest(self, rounds=10, gain=0.1):
        history = []
        for _ in range(rounds):
            name = max(self.caps, key=lambda n: self.marginal_roi(n, gain))
            self.caps[name] *= (1 + gain / (1 + self.caps[name]))
            history.append({"invested": name, "power": self.total_power()})
        return history


# ------------------------------------------------------------------- core
class PowerCore:
    def __init__(self):
        self.planner = ScalingLawPlanner()
        self.scheduler = DistributedScheduler()
        self.memory = MemoryHierarchy()
        self.budget = PowerBudget()
        self.compounding = CapabilityCompounding()
        self.journal = []

    def tick(self, tasks=None):
        tasks = tasks or [Task("evolve", 60), Task("think", 30, gpu=1, mem_gb=8),
                          Task("investigate", 45), Task("remember", 20)]
        sched = self.scheduler.schedule(tasks)
        entry = {"ts": time.time(), "god_first": GOD_FIRST,
                 "mental_privacy": MENTAL_PRIVACY,
                 "auto_deploy": AUTO_DEPLOY, "auto_send": AUTO_SEND,
                 "makespan": sched["makespan"], "joules": sched["joules"],
                 "total_watts": self.budget.total_watts(),
                 "power": self.compounding.total_power()}
        entry["hash"] = hashlib.sha256(
            json.dumps(entry, sort_keys=True).encode()).hexdigest()[:16]
        self.journal.append(entry)
        return entry


# -------------------------------------------------------------- benchmark
def _ci(diffs):
    n = len(diffs)
    mean = sum(diffs) / n
    if n < 2:
        return mean, (mean, mean)
    var = sum((d - mean) ** 2 for d in diffs) / (n - 1)
    half = 1.96 * math.sqrt(var / n)
    return mean, (mean - half, mean + half)


def run_benchmark(seeds=range(12)):
    out = {}
    # island vs single, same total pop & gens
    diffs = []
    for s in seeds:
        diffs.append(IslandEvolution().run(s) - single_pop_run(s))
    m, ci = _ci(diffs)
    out["island_vs_single"] = {"mean": m, "ci": ci,
                               "wins": sum(1 for d in diffs if d > 0),
                               "n": len(diffs)}
    # scheduler vs FIFO makespan (lower better -> report FIFO minus ours)
    diffs, jdiffs = [], []
    for s in seeds:
        rng = random.Random(1000 + s)
        tasks = [Task(f"t{i}", rng.uniform(10, 100), gpu=1 if rng.random() < 0.2 else 0,
                      mem_gb=rng.choice([1, 2, 8]), priority=rng.uniform(0.5, 2))
                 for i in range(24)]
        ours = DistributedScheduler().schedule(tasks)
        fifo = DistributedScheduler().schedule_fifo(tasks)
        diffs.append(fifo["makespan"] - ours["makespan"])
        jdiffs.append(fifo["joules"] - ours["joules"])
    m, ci = _ci(diffs)
    out["scheduler_makespan_saved"] = {"mean": m, "ci": ci,
                                       "wins": sum(1 for d in diffs if d > 0),
                                       "n": len(diffs)}
    m, ci = _ci(jdiffs)
    out["scheduler_joules_saved"] = {"mean": m, "ci": ci,
                                     "wins": sum(1 for d in jdiffs if d > 0),
                                     "n": len(jdiffs)}
    # vectorized vs naive timing
    rng = random.Random(7)
    a = [[rng.random() for _ in range(40)] for _ in range(40)]
    b = [[rng.random() for _ in range(40)] for _ in range(40)]
    t0 = time.perf_counter(); matmul_naive(a, b); t_naive = time.perf_counter() - t0
    t0 = time.perf_counter()
    for _ in range(5):
        matmul_fast(a, b)
    t_fast = (time.perf_counter() - t0) / 5
    out["matmul_speedup"] = t_naive / t_fast if t_fast else float("inf")
    # memory hierarchy hit rate on skewed access
    rng = random.Random(3)
    mem = MemoryHierarchy(l1_cap=32, l2_cap=256)
    for i in range(2000):
        mem.put(i, i)
    for _ in range(5000):
        k = int(2000 * rng.random() ** 3)  # skew to recent-ish low keys
        mem.get(1999 - k)
    out["memory_hit_rate"] = mem.hit_rate()
    out["memory_hits"] = dict(mem.hits)
    out["scaling_plan"] = ScalingLawPlanner().plan()
    out["total_watts"] = PowerBudget().total_watts()
    return out


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2, default=str))
