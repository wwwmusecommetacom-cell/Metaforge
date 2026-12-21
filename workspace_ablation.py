#!/usr/bin/env python3
"""
20-seed ablation: does global-workspace steering (GWT-4) help evolution?

Paired design: for each seed, the same task instance and the same
starting RNG evolve with and without workspace steering. Report mean,
median and win/loss. Reported as measured, including null results.

    python3 workspace_ablation.py --seeds 20 --generations 40
"""
from __future__ import annotations

import argparse, json, random, statistics

from metaforge import OperatorBandit, evolve, make_tasks


def run_seed(seed: int, generations: int) -> dict:
    results = {}
    for label, steering in (("steered", True), ("unsteered", False)):
        task = make_tasks(random.Random(seed + 10_000))[2]  # bell curve
        result = evolve(task, OperatorBandit(), random.Random(seed + 20_000),
                        generations=generations, workspace_steering=steering)
        results[label] = result["held_out_test_fitness"]
    return {"seed": seed, **results}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--generations", type=int, default=40)
    args = ap.parse_args()

    rows = [run_seed(seed, args.generations) for seed in range(args.seeds)]
    diffs = [r["steered"] - r["unsteered"] for r in rows]
    mean_s = statistics.fmean(r["steered"] for r in rows)
    mean_u = statistics.fmean(r["unsteered"] for r in rows)
    wins = sum(1 for d in diffs if d > 0.001)
    losses = sum(1 for d in diffs if d < -0.001)
    ties = len(diffs) - wins - losses
    median = statistics.median(diffs)
    verdict = ("workspace steering helped" if statistics.fmean(diffs) > 0.005
               else "workspace steering hurt" if statistics.fmean(diffs) < -0.005
               else "no clear steering effect at this scale")

    lines = ["# Workspace-steering ablation (GWT-4)", "",
             f"{args.seeds} paired seeds, {args.generations} generations, "
             "bell-curve task. Specialist modules bid for the global "
             "workspace each generation; the broadcast winner biases "
             "operator choice in the next generation.", "",
             "| Seed | Steered | Unsteered |", "|---|---|---|"]
    lines += [f"| {r['seed']} | {r['steered']} | {r['unsteered']} |" for r in rows]
    lines += ["",
              f"Mean steered: **{mean_s:.4f}**  ",
              f"Mean unsteered: **{mean_u:.4f}**  ",
              f"Mean difference: **{statistics.fmean(diffs):+.4f}** — {verdict}.",
              f"Median difference: **{median:+.4f}**; "
              f"per-seed **{wins}W / {losses}L / {ties}T**.",
              "",
              "Reported as measured. This tests whether workspace steering "
              "helps the search; it is not evidence for or against "
              "consciousness.", ""]
    with open("WORKSPACE_ABLATION.md", "w") as f:
        f.write("\n".join(lines))
    with open("workspace_ablation.json", "w") as f:
        json.dump({"rows": rows, "mean_steered": mean_s,
                   "mean_unsteered": mean_u, "median_difference": median,
                   "wins": wins, "losses": losses, "ties": ties,
                   "verdict": verdict}, f, indent=2)
    print("\n".join(lines[-7:]))


if __name__ == "__main__":
    main()
