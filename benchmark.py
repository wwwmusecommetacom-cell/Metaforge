#!/usr/bin/env python3
"""
Multi-seed benchmark + transfer experiment.

The transfer experiment is the scientific heart of MetaForge's claim:
does a meta-learner that first learns *how to generate* on other tasks
do better on a brand-new task than a fresh meta-learner with no
experience? We measure both, across seeds, and report the difference
honestly — including if it is zero or negative.

    python3 benchmark.py --seeds 5 --generations 40
"""
from __future__ import annotations

import argparse, json, random, statistics

from domains import evolve_weights, make_knapsack, make_scheduling
from metaforge import OperatorBandit, evolve, make_tasks


def transfer_experiment(seed: int, generations: int,
                        contextual: bool = True) -> dict:
    # Experienced meta-learner: learns on knapsack + scheduling first.
    rng = random.Random(seed)
    experienced = OperatorBandit(contextual=contextual)
    evolve_weights(make_knapsack(rng), experienced, rng, generations=generations)
    evolve_weights(make_scheduling(rng), experienced, rng, generations=generations)
    bell = make_tasks(random.Random(seed + 10_000))[2]
    with_transfer = evolve(bell, experienced, random.Random(seed + 20_000),
                           generations=generations)

    # Fresh meta-learner: same target task, no prior experience.
    bell_fresh = make_tasks(random.Random(seed + 10_000))[2]
    without_transfer = evolve(bell_fresh, OperatorBandit(contextual=contextual),
                              random.Random(seed + 20_000),
                              generations=generations)
    return {"seed": seed,
            "with_transfer": with_transfer["held_out_test_fitness"],
            "without_transfer": without_transfer["held_out_test_fitness"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--generations", type=int, default=40)
    ap.add_argument("--output", default="BENCHMARK.md")
    args = ap.parse_args()

    rows = [transfer_experiment(seed, args.generations)
            for seed in range(args.seeds)]
    diffs = [r["with_transfer"] - r["without_transfer"] for r in rows]
    wins = sum(1 for d in diffs if d > 0.001)
    losses = sum(1 for d in diffs if d < -0.001)
    ties = len(diffs) - wins - losses
    median_diff = statistics.median(diffs)
    mean_with = statistics.fmean(r["with_transfer"] for r in rows)
    mean_without = statistics.fmean(r["without_transfer"] for r in rows)
    diff = mean_with - mean_without
    verdict = ("transfer helped" if diff > 0.005 else
               "transfer hurt" if diff < -0.005 else
               "no clear transfer effect at this scale")

    lines = ["# MetaForge benchmark: does learning-about-learning transfer?",
             "",
             f"{args.seeds} seeds, {args.generations} generations per task. "
             "Target task: bell-curve discovery. The experienced meta-learner "
             "first generated heuristics for knapsack allocation and deadline "
             "scheduling; the fresh one had no prior experience.",
             "",
             "| Seed | With transfer | Without transfer |",
             "|---|---|---|"]
    lines += [f"| {r['seed']} | {r['with_transfer']} | {r['without_transfer']} |"
              for r in rows]
    lines += ["",
              f"Mean with transfer: **{mean_with:.4f}**  ",
              f"Mean without transfer: **{mean_without:.4f}**  ",
              f"Difference: **{diff:+.4f}** — {verdict}.",
              f"Median difference: **{median_diff:+.4f}**; "
              f"per-seed **{wins}W / {losses}L / {ties}T**.",
              "",
              "Reported as measured. A negative or null result is information, "
              "not failure: it tells us where the meta-learner needs to improve.",
              ""]
    with open(args.output, "w") as f:
        f.write("\n".join(lines))
    with open("benchmark.json", "w") as f:
        json.dump({"rows": rows, "mean_with_transfer": mean_with,
                   "mean_without_transfer": mean_without, "verdict": verdict,
                   "median_difference": median_diff,
                   "wins": wins, "losses": losses, "ties": ties},
                  f, indent=2)
    print("\n".join(lines[-6:]))
    print(f"wrote {args.output} and benchmark.json")


if __name__ == "__main__":
    main()
