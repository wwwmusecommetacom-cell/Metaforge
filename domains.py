#!/usr/bin/env python3
"""
MetaForge domains beyond curve discovery.

Each domain asks MetaForge to *generate a heuristic algorithm* (a weight
vector that scores choices) for a different kind of real-world problem:

- knapsack    : resource allocation under a budget (optimisation)
- scheduling  : which jobs to run before their deadlines (operations)
- grid_planning: navigating to a goal around obstacles (planning)

Crucially, every domain has a computable OPTIMUM (dynamic programming or
breadth-first search), so fitness is measured as a fraction of the best
possible answer on held-out instances — not against our own opinion.
The same shared meta-learner (strategy categories: explore / tune /
recombine / simplify) guides generation in all domains, so learning
about learning can transfer between them.
"""
from __future__ import annotations

import copy, math, random, statistics
from collections import deque
from dataclasses import dataclass

from metaforge import OperatorBandit, search_phase

# ------------------------------------------------------------ weight genomes
def _explore(rng, genome, _mate=None):
    g = list(genome)
    for _ in range(max(1, len(g) // 3)):
        g[rng.randrange(len(g))] = rng.uniform(-2, 2)
    return g

def _tune(rng, genome, _mate=None):
    return [w + rng.gauss(0, 0.25) if rng.random() < 0.6 else w for w in genome]

def _recombine(rng, genome, mate):
    if mate is None:
        return _explore(rng, genome)
    return [a if rng.random() < 0.5 else b for a, b in zip(genome, mate)]

def _simplify(rng, genome, _mate=None):
    g = list(genome)
    smallest = min(range(len(g)), key=lambda i: abs(g[i]))
    g[smallest] = 0.0
    return [w * 0.9 for w in g]

WEIGHT_OPERATORS = {
    "explore": _explore,
    "tune": _tune,
    "recombine": _recombine,
    "simplify": _simplify,
}

@dataclass
class WeightTask:
    name: str
    description: str
    dim: int
    feature_names: list
    evaluate: object      # (weights, split) -> fitness in [0, 1], fraction of optimum
    baseline: float       # fitness of a naive hand-written heuristic, for honesty

    def describe(self, weights) -> str:
        terms = [f"{w:+.2f}*{name}" for w, name in zip(weights, self.feature_names)
                 if abs(w) > 0.05]
        return "score = " + (" ".join(terms) if terms else "0")

def evolve_weights(task: WeightTask, bandit: OperatorBandit, rng: random.Random,
                   generations: int = 60, population: int = 100) -> dict:
    pop = [[rng.uniform(-2, 2) for _ in range(task.dim)] for _ in range(population)]
    scored = sorted(((task.evaluate(g, "train"), g) for g in pop),
                    reverse=True, key=lambda t: t[0])
    best_fit, best = scored[0]
    reflection_log, stale, pressure = [], 0, 1.0
    archive = {}

    def weight_descriptor(weights):
        sparse = sum(1 for w in weights if abs(w) < 0.25)
        positive = sum(1 for w in weights if w > 0.25)
        negative = sum(1 for w in weights if w < -0.25)
        magnitude = statistics.fmean(abs(w) for w in weights)
        return (min(sparse, 2), min(positive, 2), min(negative, 2),
                "low" if magnitude < 0.7 else "mid" if magnitude < 1.4 else "high")

    def archive_add(fitness, weights):
        descriptor = weight_descriptor(weights)
        if descriptor not in archive or fitness > archive[descriptor][0]:
            archive[descriptor] = (fitness, weights)

    for fitness, weights in scored[:20]:
        archive_add(fitness, weights)

    for gen in range(generations):
        children = [list(g) for _, g in scored[:10]]
        while len(children) < population:
            parent_fit, parent = rng.choice(scored[:35])
            if archive and rng.random() < 0.25:
                mate = rng.choice(list(archive.values()))[1]
            else:
                mate = rng.choice(scored[:35])[1]
            phase = search_phase(gen, generations)
            contexts = ["weights", f"weights:{phase}",
                        f"{task.name}:{phase}"]
            strategy = bandit.choose_strategy(rng, contexts)
            if strategy is None:
                op_name = bandit.choose(rng, contexts=contexts)
                strategy = (op_name,)
                if rng.random() < 0.15:
                    second = bandit.choose(rng, contexts=contexts)
                    strategy = (op_name, second)
            else:
                op_name = strategy[0]
            child = copy.deepcopy(parent)
            for step in strategy:
                child = WEIGHT_OPERATORS[step](rng, child, mate)
            if pressure > 1.0 and rng.random() < 0.4:
                child = _explore(rng, child)
            child_fit = task.evaluate(child, "train")
            bandit.update(op_name, child_fit - parent_fit, contexts=contexts)
            bandit.record_strategy(contexts, strategy, child_fit - parent_fit)
            children.append(child)
        scored = sorted(((task.evaluate(g, "train"), g) for g in children),
                        reverse=True, key=lambda t: t[0])
        for fitness, weights in scored[:20]:
            archive_add(fitness, weights)
        if scored[0][0] > best_fit + 1e-6:
            best_fit, best, stale = scored[0][0], scored[0][1], 0
            if pressure > 1.0:
                pressure = 1.0
                reflection_log.append(f"gen {gen}: progress resumed; pressure normalised")
        else:
            stale += 1
        if stale >= 8 and pressure == 1.0:
            pressure = 1.8
            reflection_log.append(
                f"gen {gen}: stagnant for {stale} generations; raising exploration pressure")
            stale = 0

    return {
        "task": task.name,
        "description": task.description,
        "discovered_program": task.describe(best),
        "weights": [round(w, 3) for w in best],
        "train_fitness": round(best_fit, 4),
        "held_out_test_fitness": round(task.evaluate(best, "test"), 4),
        "naive_baseline_test_fitness": round(task.evaluate(
            [1.0] + [0.0] * (task.dim - 1), "test"), 4),
        "archive_size": len(archive),
        "reflection_log": reflection_log,
    }

# ------------------------------------------------------------------ knapsack
def _knapsack_optimum(items, capacity):
    dp = [0] * (capacity + 1)
    for weight, value in items:
        for c in range(capacity, weight - 1, -1):
            dp[c] = max(dp[c], dp[c - weight] + value)
    return dp[capacity]

def make_knapsack(rng: random.Random) -> WeightTask:
    def instances(n):
        out = []
        for _ in range(n):
            items = [(rng.randint(1, 12), rng.randint(1, 30)) for _ in range(26)]
            capacity = sum(w for w, _ in items) // 3
            out.append((items, capacity, _knapsack_optimum(items, capacity)))
        return out
    data = {"train": instances(14), "test": instances(14)}

    def evaluate(weights, split):
        ratios = []
        for items, capacity, optimum in data[split]:
            max_v = max(v for _, v in items)
            def score(item):
                w, v = item
                return (weights[0] * (v / w) / 3.0 + weights[1] * v / max_v
                        + weights[2] / w + weights[3] * (v / (w * w)))
            room, total = capacity, 0
            for w, v in sorted(items, key=score, reverse=True):
                if w <= room:
                    room -= w; total += v
            ratios.append(total / optimum if optimum else 1.0)
        return statistics.fmean(ratios)

    return WeightTask(
        "knapsack_allocation",
        "allocate a limited budget across items for maximum value (optimisation)",
        4, ["value_density", "value", "lightness", "value_per_weight_sq"],
        evaluate, baseline=0.0)

# ---------------------------------------------------------------- scheduling
def _scheduling_optimum(jobs):
    horizon = max(d for _, d, _ in jobs)
    dp = [0] * (horizon + 1)
    for duration, deadline, profit in sorted(jobs, key=lambda j: j[1]):
        for t in range(deadline - duration, -1, -1):
            dp[t + duration] = max(dp[t + duration], dp[t] + profit)
    return max(dp)

def make_scheduling(rng: random.Random) -> WeightTask:
    def instances(n):
        out = []
        for _ in range(n):
            jobs = []
            for _ in range(20):
                duration = rng.randint(1, 6)
                deadline = duration + rng.randint(0, 28)
                profit = rng.randint(1, 40)
                jobs.append((duration, deadline, profit))
            out.append((jobs, _scheduling_optimum(jobs)))
        return out
    data = {"train": instances(14), "test": instances(14)}

    def evaluate(weights, split):
        ratios = []
        for jobs, optimum in data[split]:
            max_p = max(p for _, _, p in jobs)
            def score(job):
                duration, deadline, profit = job
                return (weights[0] * (profit / duration) / 10.0
                        + weights[1] * profit / max_p
                        - weights[2] * deadline / 34.0
                        - weights[3] * duration / 6.0
                        + weights[4] * profit / (deadline + 1) / 4.0)
            clock, total = 0, 0
            for duration, deadline, profit in sorted(jobs, key=score, reverse=True):
                if clock + duration <= deadline:
                    clock += duration; total += profit
            ratios.append(total / optimum if optimum else 1.0)
        return statistics.fmean(ratios)

    return WeightTask(
        "deadline_scheduling",
        "choose which jobs to run before their deadlines for maximum profit (operations)",
        5, ["profit_rate", "profit", "earliness", "brevity", "urgent_profit"],
        evaluate, baseline=0.0)

# --------------------------------------------------------------- grid planning
def _bfs_optimum(grid, start, goal):
    dist = {start: 0}
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        if (x, y) == goal:
            return dist[goal]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nxt = (x + dx, y + dy)
            if nxt not in dist and 0 <= nxt[0] < len(grid) and 0 <= nxt[1] < len(grid[0]) \
                    and grid[nxt[0]][nxt[1]] == 0:
                dist[nxt] = dist[(x, y)] + 1
                queue.append(nxt)
    return None

def make_grid_planning(rng: random.Random) -> WeightTask:
    size = 9
    def instances(n):
        out = []
        while len(out) < n:
            grid = [[1 if rng.random() < 0.22 else 0 for _ in range(size)]
                    for _ in range(size)]
            start, goal = (0, 0), (size - 1, size - 1)
            grid[start[0]][start[1]] = grid[goal[0]][goal[1]] = 0
            optimum = _bfs_optimum(grid, start, goal)
            if optimum:
                out.append((grid, start, goal, optimum))
        return out
    data = {"train": instances(10), "test": instances(10)}

    def run_one(weights, grid, start, goal, optimum):
        pos, visits, steps = start, {start: 1}, 0
        best_dist = abs(goal[0] - start[0]) + abs(goal[1] - start[1])
        initial_dist = best_dist
        while pos != goal and steps < size * size * 3:
            candidates = []
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nxt = (pos[0] + dx, pos[1] + dy)
                if 0 <= nxt[0] < size and 0 <= nxt[1] < size and grid[nxt[0]][nxt[1]] == 0:
                    dist = abs(goal[0] - nxt[0]) + abs(goal[1] - nxt[1])
                    open_neighbours = sum(
                        1 for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                        if 0 <= nxt[0] + ddx < size and 0 <= nxt[1] + ddy < size
                        and grid[nxt[0] + ddx][nxt[1] + ddy] == 0)
                    score = (weights[0] * -dist / size
                             + weights[1] * -visits.get(nxt, 0)
                             + weights[2] * open_neighbours / 4.0
                             + weights[3] * -(1 if nxt in visits else 0))
                    candidates.append((score, nxt))
            if not candidates:
                break
            pos = max(candidates)[1]
            visits[pos] = visits.get(pos, 0) + 1
            steps += 1
            best_dist = min(best_dist, abs(goal[0] - pos[0]) + abs(goal[1] - pos[1]))
        if pos == goal:
            return 0.7 + 0.3 * optimum / max(steps, 1)
        return 0.5 * (1 - best_dist / initial_dist)

    def evaluate(weights, split):
        return statistics.fmean(run_one(weights, *inst) for inst in data[split])

    return WeightTask(
        "grid_planning",
        "navigate to a goal around obstacles, efficiently (planning)",
        4, ["goal_closeness", "novelty", "openness", "avoid_revisits"],
        evaluate, baseline=0.0)

def make_weight_tasks(rng: random.Random) -> list[WeightTask]:
    return [make_knapsack(rng), make_scheduling(rng), make_grid_planning(rng)]
