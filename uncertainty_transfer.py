# MetaForge — Douglas Shane Davis with Muse, Copilot, Supernova, Wally, DeepSeek, Gemma. Apache-2.0.
# ​‌​​‌‌​‌​‌​​​‌​‌​‌​‌​‌​​​‌​​​​​‌​‌​​​‌‌​​‌​​‌‌‌‌​‌​‌​​‌​​‌​​​‌‌‌​‌​​​‌​‌​​‌​‌‌​‌​‌​​​‌​​​‌​​‌‌‌‌​‌​‌​‌​‌​‌​​​‌‌‌​​‌​‌‌​‌​​‌‌​​‌​​​‌‌​​​​​​‌‌​​‌​​​‌‌​‌‌​
#!/usr/bin/env python3
"""
Uncertainty-aware transfer (2026-12-21).

After negative transfer from similar tasks (-0.0067, 30 seeds):
transferred knowledge should arrive HUMBLE. Decay the bandit's
evidence (pulls/rewards scaled down, preserving ratios but not
confidence) and raise exploration on the new task. Ablate decay
factors on the similar-transfer protocol, paired seeds.
"""
from __future__ import annotations

import json, random, statistics

from metaforge import OperatorBandit, evolve, make_tasks


def decay(bandit: OperatorBandit, factor: float, epsilon: float):
    for op in bandit.pulls:
        bandit.pulls[op] = int(bandit.pulls[op] * factor)
        bandit.reward[op] *= factor
    for stats in bandit.contexts.values():
        for op in stats:
            stats[op][0] = int(stats[op][0] * factor)
            stats[op][1] *= factor
    bandit.epsilon = epsilon
    return bandit


def similar_bandit(seed, generations):
    bandit = OperatorBandit()
    tasks = make_tasks(random.Random(seed + 30_000))
    evolve(tasks[0], bandit, random.Random(seed + 40_000),
           generations=generations)
    evolve(tasks[1], bandit, random.Random(seed + 50_000),
           generations=generations)
    return bandit


def run(seeds=30, generations=40):
    arms = {"fresh": [], "similar_raw": [], "decay_0.3": [],
            "decay_0.1": [], "decay_0.03": []}
    for seed in range(seeds):
        def target(bandit):
            bell = make_tasks(random.Random(seed + 10_000))[2]
            return evolve(bell, bandit, random.Random(seed + 20_000),
                          generations=generations)[
                              "held_out_test_fitness"]
        arms["fresh"].append(target(OperatorBandit()))
        arms["similar_raw"].append(
            target(similar_bandit(seed, generations)))
        for name, factor, eps in [("decay_0.3", 0.3, 0.25),
                                  ("decay_0.1", 0.1, 0.3),
                                  ("decay_0.03", 0.03, 0.35)]:
            arms[name].append(target(decay(
                similar_bandit(seed, generations), factor, eps)))
    report = {"seeds": seeds, "generations": generations}
    for arm, scores in arms.items():
        report[arm] = {"mean": round(statistics.fmean(scores), 4),
                       "median": round(statistics.median(scores), 4)}
    for arm in arms:
        if arm == "fresh":
            continue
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
    with open("uncertainty_transfer_report.json", "w") as f:
        json.dump(report, f, indent=2)
