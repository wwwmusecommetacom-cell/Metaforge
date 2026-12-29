#!/usr/bin/env python3
"""
Wave 12 — More domains + cross-domain knowledge sharing.

New expression-discovery domains (same genome, new worlds):
damped oscillation, logistic growth, Gaussian mixture, chirp.
Knowledge sharing: operator bandit experience pooled across ALL
domains with humility decay (0.1, the Wave-uncertainty finding),
tested on a held-out domain never trained on. Generalization
measured: fresh vs pooled-humble vs pooled-raw, paired seeds.
"""
from __future__ import annotations

import json, math, random, statistics

from metaforge import OperatorBandit, Task, evolve
from uncertainty_transfer import decay


def make_new_tasks(rng: random.Random):
    def task(name, fn, lo=-3.0, hi=3.0):
        xs = [lo + (hi - lo) * i / 39 for i in range(40)]
        train = [(x, fn(x)) for x in xs[::2]]
        test = [(x, fn(x)) for x in xs[1::2]]
        return Task(name, f"discover {name}", train, test)
    a, b = rng.uniform(0.5, 1.5), rng.uniform(1.5, 3.0)
    return [
        task("damped_oscillation",
             lambda x: math.exp(-0.4 * abs(x)) * math.sin(b * x)),
        task("logistic_growth",
             lambda x: 1.0 / (1.0 + math.exp(-a * x))),
        task("gaussian_mixture",
             lambda x: math.exp(-(x + 1) ** 2)
             + 0.7 * math.exp(-(x - 1.2) ** 2 / 0.5)),
        task("chirp", lambda x: math.sin(x * x)),
    ]


def run(seeds=15, generations=30):
    from metaforge import make_tasks
    arms = {"fresh": [], "pooled_raw": [], "pooled_humble": []}
    for seed in range(seeds):
        # held-out domain: chirp, never in training pool
        def target(bandit):
            chirp = make_new_tasks(random.Random(seed + 99_000))[3]
            return evolve(chirp, bandit,
                          random.Random(seed + 20_000),
                          generations=generations)[
                              "held_out_test_fitness"]
        arms["fresh"].append(target(OperatorBandit()))
        for arm, factor in [("pooled_raw", None),
                            ("pooled_humble", 0.1)]:
            bandit = OperatorBandit()
            pool = make_tasks(random.Random(seed + 30_000))[:3] + \
                make_new_tasks(random.Random(seed + 40_000))[:3]
            for i, t in enumerate(pool):
                evolve(t, bandit, random.Random(seed + i * 1000),
                       generations=generations)
            if factor is not None:
                bandit = decay(bandit, factor, 0.3)
            arms[arm].append(target(bandit))
    report = {"seeds": seeds, "held_out_domain": "chirp",
              "training_domains": 6}
    for arm, scores in arms.items():
        report[arm] = {"mean": round(statistics.fmean(scores), 4),
                       "median": round(statistics.median(scores), 4)}
    for arm in ("pooled_raw", "pooled_humble"):
        diffs = [a - b for a, b in zip(arms[arm], arms["fresh"])]
        report[arm + "_vs_fresh"] = {
            "mean_diff": round(statistics.fmean(diffs), 4),
            "wins": sum(d > 0.001 for d in diffs),
            "losses": sum(d < -0.001 for d in diffs),
            "ties": sum(abs(d) <= 0.001 for d in diffs)}
    return report


if __name__ == "__main__":
    report = run()
    print(json.dumps(report, indent=2))
    with open("wave12_report.json", "w") as f:
        json.dump(report, f, indent=2)
