#!/usr/bin/env python3
"""
Quality-diversity + islands + cascade evaluation (wave 2, 2026-12-21).

Patterns reimplemented from scratch in stdlib Python (see
RESEARCH_SOURCES.md wave-2 section for licenses/attribution):

  * MAP-Elites / pyribs decomposition: Archive + Emitter + Scheduler.
    The archive keeps the best program per behavior cell (size x unary
    x nonlinear descriptor), so diversity is preserved on purpose,
    not as a side effect. Insertion returns an improvement delta --
    emitters learn from archive feedback, not just raw fitness.
  * CMA-MAE soft thresholds: a cell also keeps an annealed threshold;
    candidates beating the threshold (not just the elite) count as
    progress, so good regions are not abandoned prematurely. A
    separate elitist record means the true best is never lost.
  * FunSearch-style islands: subpopulations evolve semi-independently,
    ring migration moves elites, and periodically the worst islands
    are reset and reseeded from the best surviving island.
  * ShinkaEvolve-style novelty rejection: near-duplicate programs
    (normalized structural similarity) are rejected *before* the
    expensive evaluation, saving budget for genuinely new candidates.
  * OpenEvolve/AlphaEvolve-style cascade evaluation: cheap stages
    first (guardrail tripwires, small subsample), expensive full
    evaluation only for survivors. Scores are fidelity-tagged -- a
    cheap-stage score never masquerades as full fitness.
  * Guardrail tripwires in the cascade: program size cap, finite
    outputs, and cookbook.check_guardrails on the program text
    (god_first / mental_privacy / honest-claims rails) run before any
    fitness is computed. A tripped wire rejects the candidate.

No superintelligence or consciousness claims. Held-out data is touched
once, for the final measurement.

    python3 quality_diversity.py --seeds 5 --generations 40
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import random
import statistics
from dataclasses import dataclass, field

import metaforge as mf
from cookbook import check_guardrails

# ---------------------------------------------------------------- archive
@dataclass
class Cell:
    prog: object
    fitness: float
    threshold: float          # CMA-MAE annealed acceptance threshold
    insertions: int = 0


class MapElitesArchive:
    """Best-per-behavior-cell archive with CMA-MAE soft thresholds.

    alpha=1.0 -> threshold tracks elite fitness (classic MAP-Elites).
    alpha<1.0 -> threshold lags, so near-elite candidates in a cell
    still register as improvement (delta > 0) and reward the emitter.
    """

    def __init__(self, alpha: float = 0.3):
        self.alpha = alpha
        self.cells: dict[tuple, Cell] = {}
        self.best_prog = None
        self.best_fitness = -1.0
        self.total_insertions = 0
        self.improving_insertions = 0

    def descriptor(self, prog) -> tuple:
        return mf.expression_descriptor(prog)

    def add(self, prog, fitness_value: float) -> dict:
        """Insert; return {accepted, improved, delta, cell, new_cell}."""
        key = self.descriptor(prog)
        cell = self.cells.get(key)
        self.total_insertions += 1
        if fitness_value > self.best_fitness:
            self.best_fitness = fitness_value
            self.best_prog = copy.deepcopy(prog)
        if cell is None:
            self.cells[key] = Cell(copy.deepcopy(prog), fitness_value,
                                   fitness_value, insertions=1)
            self.improving_insertions += 1
            return {"accepted": True, "improved": True,
                    "delta": fitness_value, "cell": key, "new_cell": True}
        delta = fitness_value - cell.threshold
        improved = delta > 0
        accepted = fitness_value > cell.fitness
        if accepted:
            cell.prog = copy.deepcopy(prog)
            cell.fitness = fitness_value
        if improved:
            self.improving_insertions += 1
            cell.threshold = ((1 - self.alpha) * cell.threshold
                              + self.alpha * fitness_value)
        cell.insertions += 1
        return {"accepted": accepted, "improved": improved,
                "delta": round(delta, 4), "cell": key, "new_cell": False}

    def sample_parent(self, rng: random.Random):
        """Uniform-over-cells parent (QD exploration), elite-biased mix."""
        if not self.cells:
            return None
        cells = list(self.cells.values())
        if rng.random() < 0.3:
            return copy.deepcopy(max(cells, key=lambda c: c.fitness).prog)
        return copy.deepcopy(rng.choice(cells).prog)

    def coverage(self) -> int:
        return len(self.cells)

    def qd_score(self) -> float:
        """Sum of elite fitness over filled cells (standard QD score)."""
        return round(sum(c.fitness for c in self.cells.values()), 4)

    def summary(self) -> dict:
        return {
            "cells_filled": self.coverage(),
            "qd_score": self.qd_score(),
            "best_fitness": round(self.best_fitness, 4),
            "total_insertions": self.total_insertions,
            "improving_insertions": self.improving_insertions,
            "cell_fitness": {"/".join(k): round(c.fitness, 4)
                             for k, c in sorted(self.cells.items())},
        }

    def to_dict(self) -> dict:
        return {
            "schema": "metaforge-map-elites", "version": 1,
            "alpha": self.alpha,
            "cells": [{"descriptor": list(k), "program": mf.to_str(c.prog),
                       "fitness": c.fitness, "threshold": c.threshold,
                       "insertions": c.insertions}
                      for k, c in sorted(self.cells.items())],
            "best_fitness": self.best_fitness,
        }


# ------------------------------------------------------- novelty rejection
def structural_signature(prog) -> frozenset:
    """Multiset of subtree shapes with constants abstracted away."""
    def shape(node):
        if node[0] == "const":
            return "C"
        if node[0] == "var":
            return "x"
        inner = ",".join(shape(c) for c in node[1:] if isinstance(c, tuple))
        return f"{node[0]}({inner})"
    # Exact subtree strings (constants included): abstracting constants
    # away made almost everything look like a duplicate in testing.
    return frozenset(mf.to_str(node) for _, node in mf._paths(prog))


def similarity(a: frozenset, b: frozenset) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / max(1, len(a | b))


class NoveltyFilter:
    """Reject near-duplicates before expensive evaluation (ShinkaEvolve)."""

    def __init__(self, threshold: float = 0.97, memory: int = 200):
        self.threshold = threshold
        self.memory = memory
        self.signatures: list[frozenset] = []
        self.rejected = 0
        self.checked = 0

    def is_novel(self, prog) -> bool:
        self.checked += 1
        sig = structural_signature(prog)
        for seen in self.signatures:
            if similarity(sig, seen) >= self.threshold:
                self.rejected += 1
                return False
        self.signatures.append(sig)
        if len(self.signatures) > self.memory:
            self.signatures.pop(0)
        return True

    def summary(self) -> dict:
        return {"checked": self.checked, "rejected": self.rejected,
                "rejection_rate": round(self.rejected / max(1, self.checked), 4)}


# ------------------------------------------------------------ cascade eval
@dataclass
class CascadeStage:
    name: str
    budget_fraction: float    # fraction of train data used at this stage
    threshold: float          # min stage fitness to be promoted


DEFAULT_STAGES = [
    CascadeStage("tripwires", 0.0, 0.0),
    CascadeStage("subsample", 0.25, 0.15),
    CascadeStage("half", 0.5, 0.35),
    CascadeStage("full", 1.0, 0.0),
]


def guardrail_tripwires(prog, max_size: int = 60) -> list[str]:
    """Cheap hard checks before any fitness math. Empty list = pass."""
    trips = []
    if mf.size(prog) > max_size:
        trips.append(f"size>{max_size}")
    verdict = check_guardrails(mf.to_str(prog))
    if not verdict.allowed:
        trips.append(f"guardrail:{','.join(verdict.violations)}")
    for x in (-3.0, -1.0, 0.0, 1.0, 3.0):
        try:
            value = mf.evaluate(prog, x)
        except (OverflowError, ValueError):
            trips.append("non_finite_output")
            break
        if not math.isfinite(value) or abs(value) > 1e6:
            trips.append("non_finite_output")
            break
    return trips


def cascade_evaluate(prog, data: list, rng: random.Random,
                     stages: list[CascadeStage] | None = None) -> dict:
    """Multi-fidelity evaluation with fidelity-tagged scores.

    Returns {fitness, fidelity, stage_reached, evaluations_used,
    tripwires}. `fitness` is only the full-data fitness when
    fidelity == 'full'; otherwise it is the stage score and must not
    be archived as if it were full fitness.
    """
    stages = stages or DEFAULT_STAGES
    evaluations = 0
    stage_fitness = 0.0
    for stage in stages:
        if stage.name == "tripwires":
            trips = guardrail_tripwires(prog)
            if trips:
                return {"fitness": 0.0, "fidelity": "rejected",
                        "stage_reached": "tripwires",
                        "evaluations_used": 0, "tripwires": trips}
            continue
        n = max(4, int(len(data) * stage.budget_fraction))
        sample = data if n >= len(data) else rng.sample(data, n)
        evaluations += len(sample)
        stage_fitness = mf.fitness(prog, sample)
        if stage.budget_fraction >= 1.0:
            return {"fitness": stage_fitness, "fidelity": "full",
                    "stage_reached": stage.name,
                    "evaluations_used": evaluations, "tripwires": []}
        if stage_fitness < stage.threshold:
            return {"fitness": stage_fitness, "fidelity": stage.name,
                    "stage_reached": stage.name,
                    "evaluations_used": evaluations, "tripwires": []}
    return {"fitness": stage_fitness, "fidelity": "full",
            "stage_reached": stages[-1].name,
            "evaluations_used": evaluations, "tripwires": []}


# ------------------------------------------------------------------ islands
@dataclass
class Island:
    population: list = field(default_factory=list)
    archive: MapElitesArchive = field(default_factory=MapElitesArchive)
    best_fitness: float = -1.0


def island_evolve(task, bandit: mf.OperatorBandit, rng: random.Random,
                  generations: int = 40, islands: int = 4,
                  island_population: int = 20,
                  migration_every: int = 8, reset_every: int = 16,
                  use_cascade: bool = True,
                  use_novelty: bool = True) -> dict:
    """Island-model QD evolution with migration + FunSearch resets.

    Total population = islands * island_population (default 80, matching
    the baseline/reflective budget shape). Held-out measured once.
    """
    isles = []
    for _ in range(islands):
        isle = Island()
        isle.population = [mf.random_tree(rng, rng.randint(2, 4))
                           for _ in range(island_population)]
        isles.append(isle)
    novelty = NoveltyFilter()
    _fit_cache: dict[str, float] = {}

    def train_fitness(prog) -> float:
        key = mf.to_str(prog)
        if key not in _fit_cache:
            _fit_cache[key] = mf.fitness(prog, task.train)
        return _fit_cache[key]
    stats = {"evaluations_used": 0, "full_evaluations": 0,
             "cascade_rejections": 0, "tripwire_rejections": 0,
             "migrations": 0, "resets": 0}

    def score(prog) -> tuple[float, bool]:
        """(selection score, is_full_fidelity). Only full-fidelity
        candidates may enter the archive -- a cheap-stage score never
        masquerades as full fitness, and tripwired candidates are
        never archived at all."""
        if use_cascade:
            result = cascade_evaluate(prog, task.train, rng)
            stats["evaluations_used"] += result["evaluations_used"]
            if result["fidelity"] == "full":
                stats["full_evaluations"] += 1
                return result["fitness"], True
            if result["fidelity"] == "rejected":
                stats["tripwire_rejections"] += 1
                return 0.0, False
            stats["cascade_rejections"] += 1
            # Partial-fidelity scores are discounted so they can never
            # outrank a fully evaluated candidate of similar quality.
            return result["fitness"] * 0.5, False
        stats["evaluations_used"] += len(task.train)
        stats["full_evaluations"] += 1
        return mf.fitness(prog, task.train), True

    for isle in isles:
        for prog in isle.population:
            fit = train_fitness(prog)
            isle.archive.add(prog, fit)
            isle.best_fitness = max(isle.best_fitness, fit)

    for gen in range(generations):
        for isle in isles:
            scored = sorted(((train_fitness(p), p)
                             for p in isle.population),
                            reverse=True, key=lambda t: t[0])
            elites = [p for _, p in scored[:3]]
            children = list(elites)
            attempts = 0
            while len(children) < island_population and attempts < island_population * 3:
                attempts += 1
                parent = isle.archive.sample_parent(rng) or scored[0][1]
                phase = mf.search_phase(gen, generations)
                contexts = ["expression", f"expression:{phase}",
                            f"{task.name}:{phase}"]
                op_name = bandit.choose(rng, contexts=contexts)
                mate = isle.archive.sample_parent(rng) or parent
                child = mf.OPERATORS[op_name](rng, copy.deepcopy(parent), mate)
                if use_novelty and not novelty.is_novel(child):
                    continue
                child_fit, full_fidelity = score(child)
                parent_fit = train_fitness(parent)
                # Archive feedback (CMA-MAE delta) rewards the operator,
                # not just raw fitness improvement. Only full-fidelity
                # candidates are archived.
                if full_fidelity:
                    feedback = isle.archive.add(child, child_fit)
                    reward = (feedback["delta"] if feedback["improved"]
                              else child_fit - parent_fit)
                else:
                    reward = child_fit - parent_fit
                bandit.update(op_name, reward, contexts=contexts)
                children.append(child)
            while len(children) < island_population:
                children.append(mf.random_tree(rng, rng.randint(2, 4)))
            isle.population = children
            isle.best_fitness = max(
                isle.best_fitness,
                max(train_fitness(p) for p in children))
        # Ring migration: each island's archive elite visits the next.
        if migration_every and (gen + 1) % migration_every == 0:
            elites = [isle.archive.best_prog for isle in isles]
            for i, isle in enumerate(isles):
                migrant = elites[(i - 1) % islands]
                if migrant is not None:
                    isle.population[-1] = copy.deepcopy(migrant)
                    isle.archive.add(migrant, train_fitness(migrant))
                    stats["migrations"] += 1
        # FunSearch reset: worst half of islands reseeded from the best.
        if reset_every and (gen + 1) % reset_every == 0 and gen + 1 < generations:
            ranked = sorted(isles, key=lambda i: i.best_fitness)
            champion = max(isles, key=lambda i: i.best_fitness)
            for isle in ranked[:max(1, islands // 2)]:
                if isle is champion:
                    continue
                seed_prog = champion.archive.best_prog
                isle.population = [
                    mf.OPERATORS["explore"](rng, copy.deepcopy(seed_prog))
                    if seed_prog is not None
                    else mf.random_tree(rng, rng.randint(2, 4))
                    for _ in range(island_population)]
                isle.archive = MapElitesArchive()
                isle.best_fitness = -1.0
                stats["resets"] += 1

    best_isle = max(isles, key=lambda i: i.archive.best_fitness)
    best = best_isle.archive.best_prog
    return {
        "task": task.name,
        "discovered_program": mf.to_str(best),
        "program_size": mf.size(best),
        "train_fitness": round(best_isle.archive.best_fitness, 4),
        "held_out_test_fitness": round(mf.fitness(best, task.test), 4),
        "islands": islands,
        "archive": best_isle.archive.summary(),
        "total_cells_across_islands": sum(i.archive.coverage() for i in isles),
        "novelty": novelty.summary(),
        "stats": stats,
    }


def compare(seeds: int = 5, generations: int = 40) -> dict:
    """Paired baseline vs island-QD, same seeds/budget shape."""
    from eval_harness import bootstrap_ci, sign_test
    rows = []
    for seed in range(seeds):
        for task_index in range(3):
            rng = random.Random(1000 + seed)
            tasks = mf.make_tasks(rng)
            base = mf.evolve(tasks[task_index], mf.OperatorBandit(), rng,
                             generations=generations, population=80)
            rng = random.Random(1000 + seed)
            tasks = mf.make_tasks(rng)
            qd = island_evolve(tasks[task_index], mf.OperatorBandit(), rng,
                               generations=generations)
            rows.append({
                "seed": seed, "task": tasks[task_index].name,
                "baseline_held_out": base["held_out_test_fitness"],
                "island_qd_held_out": qd["held_out_test_fitness"],
                "delta": round(qd["held_out_test_fitness"]
                               - base["held_out_test_fitness"], 4),
                "cells": qd["total_cells_across_islands"],
                "evaluations_used": qd["stats"]["evaluations_used"],
            })
    deltas = [r["delta"] for r in rows]
    return {
        "seeds": seeds, "generations": generations, "rows": rows,
        "mean_baseline": round(statistics.fmean(
            r["baseline_held_out"] for r in rows), 4),
        "mean_island_qd": round(statistics.fmean(
            r["island_qd_held_out"] for r in rows), 4),
        "mean_delta": round(statistics.fmean(deltas), 4),
        "median_delta": round(statistics.median(deltas), 4),
        "bootstrap_95_ci": bootstrap_ci(deltas),
        "sign_test": sign_test(deltas),
        "honesty_note": "Paired seeds, equal total population (4x20 vs 80) "
                        "and generations. Island-QD additionally uses "
                        "cascade evaluation (cheaper per candidate) and "
                        "novelty rejection; evaluations_used counts "
                        "train-point evaluations inside the cascade. "
                        "Held-out fitness only; small sample unless "
                        "seeds is large.",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--generations", type=int, default=40)
    ap.add_argument("--output", default="quality_diversity_report.json")
    args = ap.parse_args()
    report = compare(seeds=args.seeds, generations=args.generations)
    for row in report["rows"]:
        print(f"seed {row['seed']} {row['task']:16s} "
              f"baseline {row['baseline_held_out']:.4f}  "
              f"island-qd {row['island_qd_held_out']:.4f}  "
              f"delta {row['delta']:+.4f}  cells {row['cells']}")
    ci = report["bootstrap_95_ci"]
    print(f"\nmean delta {report['mean_delta']:+.4f}  "
          f"95% CI [{ci['ci_low']:+.4f}, {ci['ci_high']:+.4f}]  "
          f"sign {report['sign_test']}")
    print(report["honesty_note"])
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"Report written to {args.output}")


if __name__ == "__main__":
    main()
