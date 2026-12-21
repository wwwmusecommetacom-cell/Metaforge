#!/usr/bin/env python3
"""
Similarity-weighted transfer (2026-12-21, after the 50-seed null).

Hypothesis: the null came from transferring across genome types
(weight-vector heuristics -> expression-tree discovery). Experience
should transfer where tasks are SIMILAR. Three arms, paired seeds:
  fresh            no prior experience
  dissimilar       knapsack + scheduling (weight genome) -> bell
  similar          quadratic + wave (expression genome) -> bell
Held-out fitness, mean/median/W-L-T, reported as measured.
"""
from __future__ import annotations

import json, random, statistics

from domains import evolve_weights, make_knapsack, make_scheduling
from metaforge import OperatorBandit, evolve, make_tasks


def run(seeds=30, generations=40):
    arms = {"fresh": [], "dissimilar": [], "similar": []}
    for seed in range(seeds):
        # fresh
        bell = make_tasks(random.Random(seed + 10_000))[2]
        arms["fresh"].append(evolve(
            bell, OperatorBandit(), random.Random(seed + 20_000),
            generations=generations)["held_out_test_fitness"])
        # dissimilar (the old protocol)
        rng = random.Random(seed)
        bandit = OperatorBandit()
        evolve_weights(make_knapsack(rng), bandit, rng,
                       generations=generations)
        evolve_weights(make_scheduling(rng), bandit, rng,
                       generations=generations)
        bell = make_tasks(random.Random(seed + 10_000))[2]
        arms["dissimilar"].append(evolve(
            bell, bandit, random.Random(seed + 20_000),
            generations=generations)["held_out_test_fitness"])
        # similar (same genome family)
        bandit = OperatorBandit()
        tasks = make_tasks(random.Random(seed + 30_000))
        evolve(tasks[0], bandit, random.Random(seed + 40_000),
               generations=generations)
        evolve(tasks[1], bandit, random.Random(seed + 50_000),
               generations=generations)
        bell = make_tasks(random.Random(seed + 10_000))[2]
        arms["similar"].append(evolve(
            bell, bandit, random.Random(seed + 20_000),
            generations=generations)["held_out_test_fitness"])
    report = {"seeds": seeds, "generations": generations}
    for arm, scores in arms.items():
        report[arm] = {"mean": round(statistics.fmean(scores), 4),
                       "median": round(statistics.median(scores), 4)}
    for arm in ("dissimilar", "similar"):
        diffs = [a - b for a, b in zip(arms[arm], arms["fresh"])]
        report[arm + "_vs_fresh"] = {
            "mean_diff": round(statistics.fmean(diffs), 4),
            "median_diff": round(statistics.median(diffs), 4),
            "wins": sum(d > 0.001 for d in diffs),
            "losses": sum(d < -0.001 for d in diffs),
            "ties": sum(abs(d) <= 0.001 for d in diffs)}
    return report


if __name__ == "__main__":
    report = run()
    print(json.dumps(report, indent=2))
    with open("similarity_transfer_report.json", "w") as f:
        json.dump(report, f, indent=2)
