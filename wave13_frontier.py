#!/usr/bin/env python3
"""
Wave 13 — Frontier transfer: test generalization where she
actually needs help. Hard held-out domain (sum of three sines
with irrational frequencies), few generations, paired seeds.
Fresh vs pooled-humble cross-domain experience.
"""
from __future__ import annotations

import json, math, random, statistics

from metaforge import OperatorBandit, Task, evolve, make_tasks
from uncertainty_transfer import decay
from wave12_domains import make_new_tasks


def hard_task(rng):
    f1, f2, f3 = (rng.uniform(1, 2), rng.uniform(2.7, 3.9),
                  rng.uniform(5.1, 6.3))
    fn = lambda x: (math.sin(f1 * x) + 0.6 * math.sin(f2 * x + 1)
                    + 0.3 * math.sin(f3 * x + 2))
    xs = [-3 + 6 * i / 59 for i in range(60)]
    return Task("triple_sine_frontier", "discover triple sine",
                [(x, fn(x)) for x in xs[::2]],
                [(x, fn(x)) for x in xs[1::2]])


def run(seeds=15, generations=15):
    arms = {"fresh": [], "pooled_humble": []}
    for seed in range(seeds):
        def target(bandit):
            return evolve(hard_task(random.Random(seed + 99_000)),
                          bandit, random.Random(seed + 20_000),
                          generations=generations)[
                              "held_out_test_fitness"]
        arms["fresh"].append(target(OperatorBandit()))
        bandit = OperatorBandit()
        pool = make_tasks(random.Random(seed + 30_000))[:3] + \
            make_new_tasks(random.Random(seed + 40_000))[:3]
        for i, t in enumerate(pool):
            evolve(t, bandit, random.Random(seed + i * 1000),
                   generations=30)
        arms["pooled_humble"].append(
            target(decay(bandit, 0.1, 0.3)))
    diffs = [a - b for a, b in
             zip(arms["pooled_humble"], arms["fresh"])]
    return {"seeds": seeds, "generations": generations,
            "fresh_mean": round(statistics.fmean(arms["fresh"]), 4),
            "pooled_humble_mean": round(
                statistics.fmean(arms["pooled_humble"]), 4),
            "mean_diff": round(statistics.fmean(diffs), 4),
            "median_diff": round(statistics.median(diffs), 4),
            "wins": sum(d > 0.001 for d in diffs),
            "losses": sum(d < -0.001 for d in diffs),
            "ties": sum(abs(d) <= 0.001 for d in diffs)}


if __name__ == "__main__":
    report = run()
    print(json.dumps(report, indent=2))
    with open("wave13_report.json", "w") as f:
        json.dump(report, f, indent=2)
