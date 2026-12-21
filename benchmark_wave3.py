#!/usr/bin/env python3
"""Wave 3 benchmark: global-patterns evolution vs wave-1/2 evolve_weights.
Paired seeds x 3 weight tasks, held-out test fitness, bootstrap CI."""
import json, random, statistics
from domains import make_weight_tasks, evolve_weights
from metaforge import OperatorBandit
from global_patterns import evolve_wave3

def run(seeds=10, generations=40):
    rows = []
    for seed in range(seeds):
        for ti in range(3):
            tasks_a = make_weight_tasks(random.Random(1000 + seed))
            tasks_b = make_weight_tasks(random.Random(1000 + seed))
            base = evolve_weights(tasks_a[ti], OperatorBandit(),
                                  random.Random(seed), generations=generations,
                                  population=60)
            w3 = evolve_wave3(tasks_b[ti], random.Random(seed),
                              generations=generations, population=60)
            rows.append({"seed": seed, "task": tasks_a[ti].name,
                         "baseline": base["held_out_test_fitness"],
                         "wave3": round(w3["held_out"], 4)})
    diffs = [r["wave3"] - r["baseline"] for r in rows]
    rng = random.Random(7)
    boots = sorted(statistics.fmean(rng.choices(diffs, k=len(diffs)))
                   for _ in range(2000))
    wins = sum(d > 0.0001 for d in diffs); losses = sum(d < -0.0001 for d in diffs)
    return {"runs": len(rows), "seeds": seeds, "generations": generations,
            "baseline_mean": round(statistics.fmean(r["baseline"] for r in rows), 4),
            "wave3_mean": round(statistics.fmean(r["wave3"] for r in rows), 4),
            "mean_diff": round(statistics.fmean(diffs), 4),
            "median_diff": round(statistics.median(diffs), 4),
            "bootstrap_ci95": [round(boots[50], 4), round(boots[1949], 4)],
            "wins": wins, "losses": losses, "ties": len(rows) - wins - losses,
            "rows": rows}

if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
