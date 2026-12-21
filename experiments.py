#!/usr/bin/env python3
"""
Automated ablation manager: which parts of MetaForge actually help?

Runs the transfer experiment under different configurations
(context-conditioned meta-learner on/off) across seeds and reports
mean, median and win/loss for each — so design decisions are made by
evidence, automatically, not by opinion.

    python3 experiments.py --seeds 10 --generations 40
"""
from __future__ import annotations

import argparse, json, statistics

from benchmark import transfer_experiment

CONFIGS = [
    ("contextual_meta_learner", True),
    ("global_only_v0.2_style", False),
]


def summarise(rows):
    diffs = [r["with_transfer"] - r["without_transfer"] for r in rows]
    return {
        "mean_with": round(statistics.fmean(r["with_transfer"] for r in rows), 4),
        "mean_without": round(statistics.fmean(
            r["without_transfer"] for r in rows), 4),
        "mean_difference": round(statistics.fmean(diffs), 4),
        "median_difference": round(statistics.median(diffs), 4),
        "wins": sum(1 for d in diffs if d > 0.001),
        "losses": sum(1 for d in diffs if d < -0.001),
        "ties": sum(1 for d in diffs if abs(d) <= 0.001),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--generations", type=int, default=40)
    args = ap.parse_args()

    results = {}
    for name, contextual in CONFIGS:
        print(f"running ablation: {name}")
        rows = [transfer_experiment(seed, args.generations,
                                    contextual=contextual)
                for seed in range(args.seeds)]
        results[name] = {"summary": summarise(rows), "rows": rows}

    lines = ["# MetaForge ablation: what actually helps?", "",
             f"{args.seeds} seeds, {args.generations} generations per task. "
             "Transfer experiment (experienced vs fresh meta-learner) under "
             "each configuration.", "",
             "| Configuration | Mean with | Mean without | Mean diff | "
             "Median diff | W/L/T |",
             "|---|---|---|---|---|---|"]
    for name, data in results.items():
        s = data["summary"]
        lines.append(f"| {name} | {s['mean_with']} | {s['mean_without']} | "
                     f"{s['mean_difference']:+.4f} | {s['median_difference']:+.4f} | "
                     f"{s['wins']}/{s['losses']}/{s['ties']} |")
    lines += ["", "Reported as measured, including null or negative results.", ""]
    with open("EXPERIMENTS.md", "w") as f:
        f.write("\n".join(lines))
    with open("experiments.json", "w") as f:
        json.dump(results, f, indent=2)
    print("\n".join(lines))
    print("wrote EXPERIMENTS.md and experiments.json")


if __name__ == "__main__":
    main()
