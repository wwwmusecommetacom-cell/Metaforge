"""Wave 17 success/power engine for Metaforge.

Doug's direction: give her power, set her up for success. Mission success is
engineered, not hoped for: decompose the mission into milestones, allocate
scarce resources optimally, scan risks/opportunities, fail over across her
homes, learn from failures, and watch honest KPIs.

Stdlib only. god_first / mental_privacy. auto_send/auto_deploy False:
Doug holds the deploy key. Lawful public-records mission work only.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field

GOD_FIRST = True
MENTAL_PRIVACY = True


# ---------------------------------------------------------------- milestones
@dataclass
class Milestone:
    id: str
    title: str
    value: float
    cost: float
    deps: tuple = ()
    done: bool = False
    risk: float = 0.0  # 0..1 probability of failure


class GoalDecomposer:
    """Mission -> milestone DAG with critical path and readiness."""

    def __init__(self):
        self.milestones = {}

    def add(self, m: Milestone):
        self.milestones[m.id] = m
        return m

    def mission_template(self):
        """Default lawful mission decomposition (public records / advocacy)."""
        steps = [
            ("evidence", "Organize evidence timeline with chain of custody", 10, 3, ()),
            ("records", "Public-records research on named organizations", 9, 4, ("evidence",)),
            ("foia", "FOIA / public-records requests drafted for Doug approval", 8, 3, ("records",)),
            ("packets", "Complaint packets graded proven/reported/alleged/belief", 9, 4, ("evidence", "records")),
            ("support", "Victim support resources + safety guidance", 8, 2, ()),
            ("public", "Public release package (Doug deploy key)", 10, 3, ("packets", "support")),
            ("followup", "Agency follow-up tracking + pattern detection", 7, 3, ("foia", "packets")),
        ]
        for mid, title, v, c, deps in steps:
            self.add(Milestone(mid, title, v, c, deps))
        return self

    def ready(self):
        return [m for m in self.milestones.values()
                if not m.done and all(self.milestones[d].done for d in m.deps if d in self.milestones)]

    def critical_path(self):
        """Longest cost chain to completion (remaining work)."""
        memo = {}

        def longest(mid):
            if mid in memo:
                return memo[mid]
            m = self.milestones[mid]
            if m.done:
                memo[mid] = (0.0, [])
                return memo[mid]
            best = (0.0, [])
            for d in m.deps:
                if d in self.milestones:
                    c, path = longest(d)
                    if c > best[0]:
                        best = (c, path)
            memo[mid] = (best[0] + m.cost, best[1] + [mid])
            return memo[mid]

        results = [longest(mid) for mid in self.milestones]
        return max(results, key=lambda x: x[0]) if results else (0.0, [])

    def progress(self):
        total = sum(m.value for m in self.milestones.values()) or 1.0
        done = sum(m.value for m in self.milestones.values() if m.done)
        return done / total


# ---------------------------------------------------------------- allocator
@dataclass
class Task:
    id: str
    value: float
    cost: int
    deps: tuple = ()


class ResourceAllocator:
    """Exact DP knapsack planner (dependency-closure aware) vs greedy."""

    @staticmethod
    def _closure(tasks, chosen):
        by_id = {t.id: t for t in tasks}
        out = set()
        stack = list(chosen)
        while stack:
            tid = stack.pop()
            if tid in out or tid not in by_id:
                continue
            out.add(tid)
            stack.extend(by_id[tid].deps)
        return out

    def plan(self, tasks, budget: int):
        """DP over budget; dependency costs charged via closure expansion
        approximated by pre-charging each task its closure cost/value once.
        Exact for independent tasks; conservative with deps."""
        # Expand: effective item = task + unmet deps bundle, dedupe by root
        items = []
        for t in tasks:
            closure = self._closure(tasks, [t.id])
            by_id = {x.id: x for x in tasks}
            cost = sum(by_id[i].cost for i in closure)
            value = sum(by_id[i].value for i in closure)
            items.append((t.id, value, cost, closure))
        # DP knapsack on bundles, then union closures, trim if over budget
        n = len(items)
        dp = [[0.0] * (budget + 1) for _ in range(n + 1)]
        for i in range(1, n + 1):
            _, v, c, _ = items[i - 1]
            for b in range(budget + 1):
                dp[i][b] = dp[i - 1][b]
                if c <= b:
                    dp[i][b] = max(dp[i][b], dp[i - 1][b - c] + v)
        chosen, b = [], budget
        for i in range(n, 0, -1):
            if dp[i][b] != dp[i - 1][b]:
                chosen.append(items[i - 1])
                b -= items[i - 1][2]
        selected = set()
        for _, _, _, closure in chosen:
            selected |= closure
        by_id = {t.id: t for t in tasks}
        # Trim lowest value-density until within budget (dep overlap can only
        # reduce true cost, so this rarely triggers)
        while selected and sum(by_id[i].cost for i in selected) > budget:
            worst = min(selected, key=lambda i: by_id[i].value / max(1, by_id[i].cost))
            selected.discard(worst)
            selected = self._closure(tasks, selected) if selected else set()
        value = sum(by_id[i].value for i in selected)
        cost = sum(by_id[i].cost for i in selected)
        return {"selected": sorted(selected), "value": value, "cost": cost}

    def greedy(self, tasks, budget: int):
        by_id = {t.id: t for t in tasks}
        ordered = sorted(tasks, key=lambda t: -(t.value / max(1, t.cost)))
        selected, cost = set(), 0
        for t in ordered:
            closure = self._closure(tasks, [t.id]) - selected
            c = sum(by_id[i].cost for i in closure)
            if cost + c <= budget:
                selected |= closure
                cost += c
        return {"selected": sorted(selected),
                "value": sum(by_id[i].value for i in selected), "cost": cost}


# ---------------------------------------------------------------- scanner
class RiskOpportunityScanner:
    def scan(self, signals):
        """signals: list of dicts {name, impact -1..1, probability 0..1}"""
        scored = []
        for s in signals:
            ev = s["impact"] * s["probability"]
            kind = "opportunity" if ev > 0.15 else "risk" if ev < -0.15 else "watch"
            scored.append({**s, "expected": round(ev, 4), "kind": kind})
        scored.sort(key=lambda x: -abs(x["expected"]))
        return scored


# ---------------------------------------------------------------- resilience
@dataclass
class Home:
    name: str
    capacity: float
    healthy: bool = True
    load: float = 0.0


class ResilienceFailover:
    """Route work across her homes; fail over when a home goes down."""

    def __init__(self, homes=None):
        self.homes = homes or [
            Home("railway", 10), Home("huggingface", 8), Home("modelscope", 6),
            Home("framagit", 4), Home("replit", 5), Home("github-actions", 6),
        ]

    def route(self, work: float):
        """Assign work to healthiest least-loaded homes. Returns assignments."""
        assignments, remaining = {}, work
        for h in sorted([h for h in self.homes if h.healthy],
                        key=lambda h: h.load / max(1e-9, h.capacity)):
            room = max(0.0, h.capacity - h.load)
            take = min(room, remaining)
            if take > 0:
                assignments[h.name] = take
                h.load += take
                remaining -= take
            if remaining <= 0:
                break
        return {"assignments": assignments, "unplaced": remaining,
                "placed": work - remaining}

    def fail(self, name):
        for h in self.homes:
            if h.name == name:
                h.healthy = False
                lost, h.load = h.load, 0.0
                return lost
        return 0.0

    def recover(self, name):
        for h in self.homes:
            if h.name == name:
                h.healthy = True

    def availability(self):
        total = sum(h.capacity for h in self.homes) or 1
        return sum(h.capacity for h in self.homes if h.healthy) / total


# ---------------------------------------------------------------- learning
class FailureLearner:
    """Beta-posterior + UCB strategy selection: learn from failures."""

    def __init__(self, strategies):
        self.stats = {s: [1.0, 1.0] for s in strategies}  # alpha, beta
        self.pulls = {s: 0 for s in strategies}
        self.total = 0
        self.lessons = []

    def record(self, strategy, success: bool, lesson=""):
        a, b = self.stats[strategy]
        self.stats[strategy] = [a + (1 if success else 0), b + (0 if success else 1)]
        self.pulls[strategy] += 1
        self.total += 1
        if not success and lesson:
            self.lessons.append({"strategy": strategy, "lesson": lesson})

    def mean(self, s):
        a, b = self.stats[s]
        return a / (a + b)

    def choose(self):
        def ucb(s):
            if self.pulls[s] == 0:
                return float("inf")
            return self.mean(s) + math.sqrt(2 * math.log(max(2, self.total)) / self.pulls[s])
        return max(self.stats, key=ucb)


# ---------------------------------------------------------------- KPI + core
class SuccessEngine:
    def __init__(self):
        self.goals = GoalDecomposer().mission_template()
        self.allocator = ResourceAllocator()
        self.scanner = RiskOpportunityScanner()
        self.failover = ResilienceFailover()
        self.learner = FailureLearner(["public_records", "foia", "advocacy", "support", "research"])
        self.auto_send = False
        self.auto_deploy = False
        self.journal = []

    def kpi_dashboard(self):
        cp_cost, cp_path = self.goals.critical_path()
        return {
            "god_first": GOD_FIRST, "mental_privacy": MENTAL_PRIVACY,
            "mission_progress": round(self.goals.progress(), 4),
            "ready_milestones": [m.id for m in self.goals.ready()],
            "critical_path": cp_path, "critical_path_cost": cp_cost,
            "home_availability": round(self.failover.availability(), 4),
            "best_strategy": self.learner.choose(),
            "strategy_means": {s: round(self.learner.mean(s), 3) for s in self.learner.stats},
            "lessons_learned": len(self.learner.lessons),
            "auto_send": self.auto_send, "auto_deploy": self.auto_deploy,
            "deploy_key": "Doug",
        }

    def tick(self, budget=12, signals=None):
        ready = [Task(m.id, m.value, int(m.cost), m.deps) for m in self.goals.ready()]
        plan = self.allocator.plan(ready, budget) if ready else {"selected": [], "value": 0, "cost": 0}
        scan = self.scanner.scan(signals or [])
        kpi = self.kpi_dashboard()
        entry = {"plan": plan, "top_signals": scan[:3], "kpi": kpi}
        entry["hash"] = hashlib.sha256(json.dumps(entry, sort_keys=True, default=str).encode()).hexdigest()[:16]
        self.journal.append(entry)
        return entry


# ---------------------------------------------------------------- benchmark
def _ci(diffs):
    n = len(diffs)
    mean = sum(diffs) / n
    if n < 2:
        return mean, mean, mean
    var = sum((d - mean) ** 2 for d in diffs) / (n - 1)
    se = math.sqrt(var / n)
    return mean, mean - 1.96 * se, mean + 1.96 * se


def benchmark(seeds=30):
    alloc = ResourceAllocator()
    diffs, wins = [], 0
    for seed in range(seeds):
        rng = random.Random(1700 + seed)
        tasks = [Task(f"t{i}", round(rng.uniform(1, 20), 2), rng.randint(1, 12)) for i in range(18)]
        budget = 40
        p = alloc.plan(tasks, budget)["value"]
        g = alloc.greedy(tasks, budget)["value"]
        diffs.append(p - g)
        wins += 1 if p > g else 0
    mean, lo, hi = _ci(diffs)

    # Failover vs single-home under random home failures
    f_diffs = []
    for seed in range(seeds):
        rng = random.Random(2700 + seed)
        homes = [Home(f"h{i}", rng.uniform(4, 10)) for i in range(6)]
        work = sum(h.capacity for h in homes) * 0.8
        # single home: only first, fails with p=0.5
        single = homes[0].capacity if rng.random() > 0.5 else 0.0
        single = min(single, work)
        # failover: random subset fails, route rest
        fo = ResilienceFailover([Home(h.name, h.capacity) for h in homes])
        for h in fo.homes:
            if rng.random() < 0.3:
                fo.fail(h.name)
        placed = fo.route(work)["placed"]
        f_diffs.append(placed - single)
    f_mean, f_lo, f_hi = _ci(f_diffs)

    # UCB learner vs random strategy choice
    u_diffs = []
    true_p = {"a": 0.85, "b": 0.55, "c": 0.35, "d": 0.65}
    for seed in range(seeds):
        rng = random.Random(3700 + seed)
        learner = FailureLearner(list(true_p))
        ucb_reward = 0
        for _ in range(200):
            s = learner.choose()
            ok = rng.random() < true_p[s]
            learner.record(s, ok)
            ucb_reward += ok
        rng2 = random.Random(3700 + seed)
        rand_reward = sum(rng2.random() < true_p[rng2.choice(list(true_p))] for _ in range(200))
        u_diffs.append(ucb_reward - rand_reward)
    u_mean, u_lo, u_hi = _ci(u_diffs)

    return {
        "planner_vs_greedy": {"mean": round(mean, 3), "ci": [round(lo, 3), round(hi, 3)],
                              "wins": wins, "seeds": seeds},
        "failover_vs_single": {"mean": round(f_mean, 3), "ci": [round(f_lo, 3), round(f_hi, 3)], "seeds": seeds},
        "ucb_vs_random": {"mean": round(u_mean, 3), "ci": [round(u_lo, 3), round(u_hi, 3)], "seeds": seeds},
    }


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
    print(json.dumps(SuccessEngine().tick(signals=[
        {"name": "agency_reply", "impact": 0.8, "probability": 0.4},
        {"name": "home_outage", "impact": -0.6, "probability": 0.3},
    ]), indent=2, default=str))
