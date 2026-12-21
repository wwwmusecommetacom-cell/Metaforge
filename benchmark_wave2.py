#!/usr/bin/env python3
"""
Wave-2 larger-seed reflective benchmark (2026-12-21).

Wave 1 reported reflective-vs-baseline mean held-out delta +0.0232 over
9 paired runs (3 seeds x 3 tasks), bootstrap 95% CI including zero.
This benchmark settles the question properly:

  * more seeds (default 15 -> 45 paired runs per arm),
  * three arms so the package is decomposed, not just praised:
      baseline            metaforge.evolve
      reflective          reflective_evolve, fragment library warmed
                          on sibling tasks first (wave-1 protocol)
      reflective_cold     reflective_evolve, empty fragment library
                          (isolates repairs+Pareto from transfer warm-up)
  * paired seeds and identical task data per arm,
  * bootstrap CI + exact sign test per comparison, per-task breakdown,
  * held-out fitness touched once per run, for the final number only.

Honesty notes are part of the output, not an afterthought. Whatever the
numbers say is what gets reported -- including if wave 1 was luck.

    python3 benchmark_wave2.py --seeds 15 --generations 40 --workers 4
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
from concurrent.futures import ProcessPoolExecutor

import metaforge as mf
import program_optimizer as po
from eval_harness import bootstrap_ci, sign_test


def _run_seed(seed: int, generations: int) -> list[dict]:
    """All three arms x three tasks for one seed (paired task data)."""
    rows = []
    for task_index in range(3):
        # Baseline.
        rng = random.Random(1000 + seed)
        tasks = mf.make_tasks(rng)
        base = mf.evolve(tasks[task_index], mf.OperatorBandit(), rng,
                         generations=generations, population=80)
        # Reflective with sibling-task fragment warm-up (wave-1 protocol).
        rng = random.Random(1000 + seed)
        tasks = mf.make_tasks(rng)
        fragments = po.FragmentLibrary()
        bandit = mf.OperatorBandit()
        for other in tasks:
            if other.name != tasks[task_index].name:
                po.reflective_evolve(other, bandit, rng,
                                     generations=generations // 2,
                                     population=80, fragments=fragments)
        warm = po.reflective_evolve(tasks[task_index], bandit, rng,
                                    generations=generations, population=80,
                                    fragments=fragments)
        # Reflective cold: no warm-up, empty library.
        rng = random.Random(1000 + seed)
        tasks = mf.make_tasks(rng)
        cold = po.reflective_evolve(tasks[task_index], mf.OperatorBandit(),
                                    rng, generations=generations,
                                    population=80,
                                    fragments=po.FragmentLibrary())
        rows.append({
            "seed": seed,
            "task": tasks[task_index].name,
            "baseline": base["held_out_test_fitness"],
            "reflective": warm["held_out_test_fitness"],
            "reflective_cold": cold["held_out_test_fitness"],
        })
    return rows


def _comparison(rows: list[dict], arm: str, reference: str) -> dict:
    deltas = [round(r[arm] - r[reference], 4) for r in rows]
    per_task = {}
    for task in sorted({r["task"] for r in rows}):
        task_deltas = [d for r, d in zip(rows, deltas) if r["task"] == task]
        per_task[task] = {
            "n": len(task_deltas),
            "mean_delta": round(statistics.fmean(task_deltas), 4),
            "median_delta": round(statistics.median(task_deltas), 4),
        }
    return {
        "arm": arm, "reference": reference, "n": len(deltas),
        "mean_delta": round(statistics.fmean(deltas), 4),
        "median_delta": round(statistics.median(deltas), 4),
        "bootstrap_95_ci": bootstrap_ci(deltas),
        "sign_test": sign_test(deltas),
        "per_task": per_task,
    }


def run(seeds: int = 15, generations: int = 40, workers: int = 1) -> dict:
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            per_seed = list(pool.map(_run_seed, range(seeds),
                                     [generations] * seeds))
    else:
        per_seed = [_run_seed(seed, generations) for seed in range(seeds)]
    rows = [row for seed_rows in per_seed for row in seed_rows]
    means = {arm: round(statistics.fmean(r[arm] for r in rows), 4)
             for arm in ("baseline", "reflective", "reflective_cold")}
    return {
        "benchmark": "wave2-reflective-larger-seed",
        "seeds": seeds, "generations": generations,
        "paired_runs_per_arm": len(rows),
        "mean_held_out": means,
        "comparisons": [
            _comparison(rows, "reflective", "baseline"),
            _comparison(rows, "reflective_cold", "baseline"),
            _comparison(rows, "reflective", "reflective_cold"),
        ],
        "rows": rows,
        "honesty_note": (
            "Paired seeds, identical task data and equal "
            "generations/population per arm. The reflective arm also "
            "spent generations//2 on each sibling task warming its "
            "fragment library, so reflective-vs-baseline measures the "
            "whole package including extra sibling-task compute; "
            "reflective_cold-vs-baseline isolates repairs+Pareto at "
            "equal budget, and reflective-vs-reflective_cold isolates "
            "the warm-up transfer. Held-out fitness only. Fitness is "
            "bounded at 1.0, so deltas compress near the ceiling."),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=15)
    ap.add_argument("--generations", type=int, default=40)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--output", default="benchmark_wave2_report.json")
    args = ap.parse_args()
    report = run(seeds=args.seeds, generations=args.generations,
                 workers=args.workers)
    print(f"paired runs per arm: {report['paired_runs_per_arm']}")
    print(f"mean held-out: {report['mean_held_out']}")
    for comp in report["comparisons"]:
        ci = comp["bootstrap_95_ci"]
        st = comp["sign_test"]
        print(f"{comp['arm']} vs {comp['reference']}: "
              f"mean delta {comp['mean_delta']:+.4f} "
              f"median {comp['median_delta']:+.4f} "
              f"95% CI [{ci['ci_low']:+.4f}, {ci['ci_high']:+.4f}] "
              f"W/L/T {st['wins']}/{st['losses']}/{st['ties']} "
              f"sign p={st['p_value']}")
    print(report["honesty_note"])
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"Report written to {args.output}")


if __name__ == "__main__":
    main()
