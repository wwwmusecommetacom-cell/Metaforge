#!/usr/bin/env python3
"""
Reflective program optimization for MetaForge (enhancement wave, 2026-12-21).

The DSPy / GEPA / TextGrad lesson, translated to MetaForge's world:
instead of blind mutation, *read the failures* and let a structured
critique steer the next candidate. No LLM is required -- the critic here
is deterministic residual analysis -- but the interfaces are shaped so an
LLM critic can be plugged in later without changing the loop.

Ideas reimplemented from scratch (see RESEARCH_SOURCES.md):
  * GEPA-style reflective evolution: keep a Pareto frontier of candidates
    (fitness vs. size vs. diversity), select parents from the frontier,
    mutate with failure feedback attached.
  * TextGrad-style "textual gradients": a critique names *how* the
    program is wrong (bias, scale, missing periodicity, curvature) and
    each diagnosis maps to a targeted repair operator.
  * DSPy-style bootstrapping: successful subtrees from elites are
    collected into a fragment library ("demonstrations") and reused as
    building blocks on later tasks -- transfer you can inspect.
  * Evaluator-optimizer loop (Anthropic cookbook pattern): generate,
    evaluate on train data only, critique, revise; held-out data is
    touched exactly once, for the final honest measurement.

Standard library only. No superintelligence or consciousness claims:
every number reported is measured on held-out data.

    python3 program_optimizer.py --seeds 5   # baseline vs reflective, measured
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import random
import statistics

import metaforge as mf

# ------------------------------------------------------------- residual critic
def residual_critique(prog, data: list) -> dict:
    """Diagnose *how* a program misses, not just by how much.

    Returns structured feedback (the "textual gradient"): mean bias,
    scale error, residual periodicity, curvature mismatch, and the
    x-region where errors concentrate. Deterministic and inspectable.
    """
    residuals = []
    for x, y in data:
        try:
            residuals.append((x, y - mf.evaluate(prog, x)))
        except (OverflowError, ValueError):
            residuals.append((x, 0.0))
    errors = [r for _, r in residuals]
    bias = statistics.fmean(errors)
    mae = statistics.fmean(abs(r) for r in errors)
    # Periodicity: correlation of residuals with sin(x) / cos(x).
    def corr(fn):
        vals = [fn(x) for x, _ in residuals]
        mv, me = statistics.fmean(vals), bias
        num = sum((v - mv) * (e - me) for v, e in zip(vals, errors))
        den = math.sqrt(sum((v - mv) ** 2 for v in vals)
                        * sum((e - me) ** 2 for e in errors)) or 1.0
        return num / den
    sin_corr, cos_corr = corr(math.sin), corr(math.cos)
    # Curvature: correlation with x^2 after removing the mean.
    quad_corr = corr(lambda x: x * x)
    # Where do errors concentrate?
    ordered = sorted(residuals)
    third = max(1, len(ordered) // 3)
    regions = {
        "left": statistics.fmean(abs(r) for _, r in ordered[:third]),
        "middle": statistics.fmean(abs(r) for _, r in ordered[third:2 * third]),
        "right": statistics.fmean(abs(r) for _, r in ordered[2 * third:]),
    }
    worst_region = max(regions, key=regions.get)
    diagnoses = []
    if abs(bias) > 0.25 * max(mae, 1e-9) and abs(bias) > 0.02:
        diagnoses.append("bias")
    if max(abs(sin_corr), abs(cos_corr)) > 0.35:
        diagnoses.append("missing_periodicity")
    if abs(quad_corr) > 0.35:
        diagnoses.append("curvature_mismatch")
    if mae > 0.5:
        diagnoses.append("scale_error")
    if not diagnoses:
        diagnoses.append("fine_tune")
    return {
        "bias": round(bias, 4), "mae": round(mae, 4),
        "sin_corr": round(sin_corr, 3), "cos_corr": round(cos_corr, 3),
        "quad_corr": round(quad_corr, 3),
        "worst_region": worst_region, "diagnoses": diagnoses,
    }


def reflective_repair(rng: random.Random, prog, critique: dict):
    """Apply the repair each diagnosis calls for (targeted mutation)."""
    child = copy.deepcopy(prog)
    for diagnosis in critique["diagnoses"]:
        if diagnosis == "bias":
            # Shift output by the measured bias (damped: trust, but verify).
            child = ("add", child, ("const", round(0.8 * critique["bias"], 3)))
        elif diagnosis == "missing_periodicity":
            wave = "sin" if abs(critique["sin_corr"]) >= abs(critique["cos_corr"]) else "cos"
            amp = round(0.5 * critique["mae"] + 0.1, 3)
            child = ("add", child,
                     ("mul", ("const", amp), (wave, ("var",))))
        elif diagnosis == "curvature_mismatch":
            coef = round(0.2 if critique["quad_corr"] > 0 else -0.2, 3)
            child = ("add", child,
                     ("mul", ("const", coef), ("sq", ("var",))))
        elif diagnosis == "scale_error":
            child = ("mul", child, ("const", round(rng.uniform(0.7, 1.4), 3)))
        else:  # fine_tune
            child = mf.op_const_tuning(rng, child)
    return child


# ------------------------------------------------------------- Pareto frontier
def pareto_frontier(candidates: list) -> list:
    """GEPA-style Pareto set over (fitness up, size down, novelty up).

    candidates: list of dicts with fitness, size, novelty, prog.
    A candidate is kept unless another is at least as good on every
    objective and strictly better on one.
    """
    frontier = []
    for cand in candidates:
        dominated = any(
            other is not cand
            and other["fitness"] >= cand["fitness"]
            and other["size"] <= cand["size"]
            and other["novelty"] >= cand["novelty"]
            and (other["fitness"] > cand["fitness"]
                 or other["size"] < cand["size"]
                 or other["novelty"] > cand["novelty"])
            for other in candidates)
        if not dominated:
            frontier.append(cand)
    return frontier


def novelty_of(prog, population_strings: set) -> float:
    """Fraction of this program's subtrees unseen in the population."""
    subtrees = [mf.to_str(node) for _, node in mf._paths(prog)]
    if not subtrees:
        return 0.0
    return sum(1 for s in subtrees if s not in population_strings) / len(subtrees)


# ---------------------------------------------------------- fragment library
class FragmentLibrary:
    """DSPy-bootstrap analogue: proven subtrees as reusable demonstrations.

    Fragments are harvested from elite programs with their measured
    context (task, fitness), deduplicated, and offered back as graft
    material on later tasks. Inspectable transfer, not hidden weights.
    """

    def __init__(self, capacity: int = 200):
        self.capacity = capacity
        self.fragments: dict[str, dict] = {}   # str -> record

    def harvest(self, prog, task_name: str, fitness_value: float) -> int:
        added = 0
        for _, node in mf._paths(prog):
            if mf.size(node) < 3 or mf.size(node) > 9:
                continue
            key = mf.to_str(node)
            record = self.fragments.get(key)
            if record is None:
                if len(self.fragments) >= self.capacity:
                    continue
                self.fragments[key] = {
                    "fragment": copy.deepcopy(node), "uses": 0,
                    "best_fitness": fitness_value, "tasks": [task_name]}
                added += 1
            else:
                record["best_fitness"] = max(record["best_fitness"],
                                             fitness_value)
                if task_name not in record["tasks"]:
                    record["tasks"].append(task_name)
        return added

    def graft(self, rng: random.Random, prog):
        """Replace a random subtree with a proven fragment."""
        if not self.fragments:
            return mf.op_subtree_mutation(rng, prog)
        records = sorted(self.fragments.values(),
                         key=lambda r: r["best_fitness"], reverse=True)
        pool = records[:max(1, len(records) // 3)]
        record = rng.choice(pool)
        record["uses"] += 1
        paths = [p for p, _ in mf._paths(prog)]
        return mf._replace(prog, rng.choice(paths),
                           copy.deepcopy(record["fragment"]))

    def summary(self) -> dict:
        return {"fragments": len(self.fragments),
                "total_uses": sum(r["uses"] for r in self.fragments.values()),
                "tasks_seen": sorted({t for r in self.fragments.values()
                                      for t in r["tasks"]})}

    def to_dict(self) -> dict:
        return {"schema": "metaforge-fragment-library", "version": 1,
                "fragments": [
                    {"program": key, "best_fitness": r["best_fitness"],
                     "uses": r["uses"], "tasks": r["tasks"]}
                    for key, r in sorted(self.fragments.items())]}


# --------------------------------------------------------- reflective evolve
def reflective_evolve(task, bandit: mf.OperatorBandit, rng: random.Random,
                      generations: int = 40, population: int = 80,
                      fragments: FragmentLibrary | None = None,
                      tracer=None) -> dict:
    """Evolution + residual critique + Pareto parents + fragment grafts.

    Same evaluation budget shape as metaforge.evolve so comparisons are
    fair; held-out fitness is measured once, at the end.
    """
    fragments = fragments if fragments is not None else FragmentLibrary()
    pop = [mf.random_tree(rng, rng.randint(2, 4)) for _ in range(population)]
    scored = sorted(((mf.fitness(p, task.train), p) for p in pop),
                    reverse=True, key=lambda t: t[0])
    best_fit, best = scored[0]
    repairs_applied = 0
    diagnosis_counts: dict[str, int] = {}

    for gen in range(generations):
        pop_strings = {mf.to_str(p) for _, p in scored[:40]}
        candidates = [{"fitness": fit, "size": mf.size(p),
                       "novelty": novelty_of(p, pop_strings), "prog": p}
                      for fit, p in scored[:40]]
        frontier = pareto_frontier(candidates)
        elites = [p for _, p in scored[:8]]
        children = list(elites)
        while len(children) < population:
            parent_entry = rng.choice(frontier)
            parent, parent_fit = parent_entry["prog"], parent_entry["fitness"]
            phase = mf.search_phase(gen, generations)
            contexts = ["expression", f"expression:{phase}",
                        f"{task.name}:{phase}"]
            roll = rng.random()
            if roll < 0.35:
                # Reflective repair: read the failures, then mutate.
                critique = residual_critique(parent, task.train)
                for d in critique["diagnoses"]:
                    diagnosis_counts[d] = diagnosis_counts.get(d, 0) + 1
                child = reflective_repair(rng, parent, critique)
                op_name = "explore"
                repairs_applied += 1
            elif roll < 0.50 and fragments.fragments:
                child = fragments.graft(rng, parent)
                op_name = "recombine"
            else:
                op_name = bandit.choose(rng, contexts=contexts)
                mate = rng.choice(frontier)["prog"]
                child = mf.OPERATORS[op_name](rng, copy.deepcopy(parent), mate)
            child_fit = mf.fitness(child, task.train)
            bandit.update(op_name, child_fit - parent_fit, contexts=contexts)
            children.append(child)
        scored = sorted(((mf.fitness(p, task.train), p) for p in children),
                        reverse=True, key=lambda t: t[0])
        if scored[0][0] > best_fit:
            best_fit, best = scored[0]
        for fit, prog in scored[:5]:
            fragments.harvest(prog, task.name, fit)
        if tracer is not None:
            tracer.event("generation", gen=gen,
                         best_train_fitness=round(scored[0][0], 4),
                         frontier_size=len(frontier))

    return {
        "task": task.name,
        "description": task.description,
        "discovered_program": mf.to_str(best),
        "program_size": mf.size(best),
        "train_fitness": round(best_fit, 4),
        "held_out_test_fitness": round(mf.fitness(best, task.test), 4),
        "reflective_repairs": repairs_applied,
        "diagnoses": diagnosis_counts,
        "fragments": fragments.summary(),
    }


def compare(seeds: int = 5, generations: int = 40) -> dict:
    """Paired comparison: baseline evolve vs reflective, same seeds/budget.

    The fragment library persists across tasks within a seed (transfer),
    exactly as the shared bandit does. Held-out fitness only.
    """
    rows = []
    for seed in range(seeds):
        for task_index in range(3):
            rng_a = random.Random(1000 + seed)
            tasks_a = mf.make_tasks(rng_a)
            base = mf.evolve(tasks_a[task_index], mf.OperatorBandit(), rng_a,
                             generations=generations, population=80)
            rng_b = random.Random(1000 + seed)
            tasks_b = mf.make_tasks(rng_b)
            fragments = FragmentLibrary()
            bandit = mf.OperatorBandit()
            # Warm the library on the other tasks first (transfer setup).
            for other in tasks_b:
                if other.name != tasks_b[task_index].name:
                    reflective_evolve(other, bandit, rng_b,
                                      generations=generations // 2,
                                      population=80, fragments=fragments)
            refl = reflective_evolve(tasks_b[task_index], bandit, rng_b,
                                     generations=generations, population=80,
                                     fragments=fragments)
            rows.append({
                "seed": seed, "task": tasks_a[task_index].name,
                "baseline_held_out": base["held_out_test_fitness"],
                "reflective_held_out": refl["held_out_test_fitness"],
                "delta": round(refl["held_out_test_fitness"]
                               - base["held_out_test_fitness"], 4),
            })
    deltas = [r["delta"] for r in rows]
    wins = sum(1 for d in deltas if d > 0.001)
    losses = sum(1 for d in deltas if d < -0.001)
    return {
        "seeds": seeds, "generations": generations, "rows": rows,
        "mean_baseline": round(statistics.fmean(
            r["baseline_held_out"] for r in rows), 4),
        "mean_reflective": round(statistics.fmean(
            r["reflective_held_out"] for r in rows), 4),
        "mean_delta": round(statistics.fmean(deltas), 4),
        "median_delta": round(statistics.median(deltas), 4),
        "wins": wins, "losses": losses,
        "ties": len(rows) - wins - losses,
        "honesty_note": "Paired seeds, equal generations/population; "
                        "reflective run also had fragment-library warm-up "
                        "on sibling tasks (transfer), so this measures the "
                        "whole reflective package, not repairs alone. "
                        "Held-out fitness only; small sample, reported "
                        "as measured.",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--generations", type=int, default=40)
    ap.add_argument("--output", default="program_optimizer_report.json")
    args = ap.parse_args()
    report = compare(seeds=args.seeds, generations=args.generations)
    for row in report["rows"]:
        print(f"seed {row['seed']} {row['task']:16s} "
              f"baseline {row['baseline_held_out']:.4f}  "
              f"reflective {row['reflective_held_out']:.4f}  "
              f"delta {row['delta']:+.4f}")
    print(f"\nmean baseline {report['mean_baseline']}  "
          f"mean reflective {report['mean_reflective']}  "
          f"mean delta {report['mean_delta']:+}  "
          f"W/L/T {report['wins']}/{report['losses']}/{report['ties']}")
    print(report["honesty_note"])
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"Report written to {args.output}")


if __name__ == "__main__":
    main()
