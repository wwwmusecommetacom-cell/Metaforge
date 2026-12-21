#!/usr/bin/env python3
"""
Run MetaForge across every domain with ONE shared meta-learner, and
write a human-readable report (REPORT.md) plus machine-readable
results (report.json). This is the automation entry point used by CI
and by `make report`.

    python3 run_all.py --seed 7            # full run
    python3 run_all.py --quick             # fast smoke run for CI
"""
from __future__ import annotations

import argparse, json, random

from domains import evolve_weights, make_weight_tasks
from metaforge import OperatorBandit, evolve, make_tasks
from self_model import build_capability_card


def run(seed: int, generations: int, memory_path: str = None) -> dict:
    rng = random.Random(seed)
    if memory_path:
        bandit = OperatorBandit.load(memory_path)
    else:
        bandit = OperatorBandit()  # shared: learning transfers across domains
    results = []
    for task in make_tasks(rng):
        print(f"generating solvers: {task.name}")
        results.append(evolve(task, bandit, rng, generations=generations))
    for task in make_weight_tasks(rng):
        print(f"generating heuristics: {task.name}")
        results.append(evolve_weights(task, bandit, rng, generations=generations))
    return {"seed": seed, "generations_per_task": generations,
            "results": results, "meta_learner": bandit.summary(),
            "context_summary": bandit.context_summary(),
            "meta_memory": bandit.to_dict(),
            "capability_card": build_capability_card(results)}


def write_report(report: dict, md_path="REPORT.md", json_path="report.json"):
    lines = [
        "# MetaForge run report",
        "",
        f"Seed {report['seed']}, {report['generations_per_task']} generations per task, "
        "one shared meta-learner across all domains.",
        "",
        "| Task | Domain | Held-out fitness | Naive baseline | Discovered program |",
        "|---|---|---|---|---|",
    ]
    for r in report["results"]:
        baseline = r.get("naive_baseline_test_fitness", "—")
        lines.append(f"| {r['task']} | {r['description']} | "
                     f"**{r['held_out_test_fitness']}** | {baseline} | "
                     f"`{r['discovered_program']}` |")
    card = report["capability_card"]
    lines += ["", "## Evidence-bounded capability self-model", "",
              f"Measured tasks: {card['measured_tasks']}; tasks with a baseline: "
              f"{card['baseline_comparisons']}; tasks above baseline: "
              f"{card['tasks_above_baseline']}.",
              "",
              card["scope_note"],
              "", "## What the meta-learner learned about learning", "",
              "| Strategy | Times used | Mean reward |", "|---|---|---|"]
    for op, s in report["meta_learner"].items():
        lines.append(f"| {op} | {s['pulls']} | {s['mean_reward']} |")
    lines += ["",
              "Fitness is measured on held-out instances the generator never saw. "
              "For knapsack, scheduling and planning it is a fraction of the "
              "provable optimum. This is prototype research code: no claim of "
              "general superintelligence, and human review is required before "
              "acting on any output.", ""]
    with open(md_path, "w") as f:
        f.write("\n".join(lines))
    with open(json_path, "w") as f:
        json.dump(report, f, indent=2)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--generations", type=int, default=60)
    ap.add_argument("--quick", action="store_true", help="fast smoke run")
    ap.add_argument("--memory-in", default=None,
                    help="load a MetaForge meta-memory JSON snapshot")
    ap.add_argument("--memory-out", default=None,
                    help="save meta-memory after the run")
    args = ap.parse_args()
    report = run(args.seed, 15 if args.quick else args.generations,
                 memory_path=args.memory_in)
    if args.memory_out:
        from metaforge import OperatorBandit
        memory = OperatorBandit.from_dict(report["meta_memory"])
        memory.save(args.memory_out)
    write_report(report)
    for r in report["results"]:
        print(f"{r['task']:24s} held-out={r['held_out_test_fitness']}")
    print("wrote REPORT.md and report.json")


if __name__ == "__main__":
    main()
