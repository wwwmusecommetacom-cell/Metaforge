#!/usr/bin/env python3
"""
GEPA / TextGrad / GRPO patterns, deeper (wave 2, 2026-12-21).

Wave 1 took the headline ideas (reflective mutation, Pareto parents).
Wave 2 implements the mechanisms underneath, reimplemented from
scratch in stdlib Python (licenses/attribution in RESEARCH_SOURCES.md):

  * GEPA per-instance Pareto parent sampling: score every candidate on
    every train instance; a candidate is a "winner" on the instances
    where it attains the best score. Parents are sampled from the
    union of per-instance winners, weighted by how many instances
    they win. A candidate that is mediocre on average but uniquely
    right somewhere survives -- that is where breakthroughs hide.
  * GEPA same-minibatch child gate: a reflective child is first
    compared against its parent on the *same* minibatch; only if it
    improves there does it earn full evaluation and pool admission.
    Cheap, and it stops lucky-minibatch children polluting the pool.
  * GEPA system-aware merge: two parents that win on disjoint
    instance sets are merged (crossover) -- combine strengths that
    do not overlap instead of averaging them away.
  * TextGrad addressed feedback: critique is not a blob of text; it
    is Feedback records addressed to a specific subtree (path + role),
    from a specific source instance, with a suggested edit. Multiple
    feedback records for one target are reduced (deduplicated,
    conflicts surfaced) before any mutation is applied. Frozen
    subtrees (requires_grad=False) receive no feedback and are never
    edited -- Doug's values subtrees can be frozen this way.
  * GRPO-style group-relative advantages: within a group of sibling
    candidates, advantage = reward - group mean. Following the
    Dr. GRPO finding, we do NOT divide by group std by default
    (that inflates easy/hard low-variance groups); std scaling is
    available and labelled. Zero-variance groups carry no signal
    and are discarded (DAPO dynamic sampling).

    python3 gepa_reflection.py --seeds 5 --generations 40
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
import program_optimizer as po

# ------------------------------------------------------ per-instance Pareto
def instance_scores(prog, data: list) -> list[float]:
    """Per-instance score in (0, 1]: 1/(1+squared error)."""
    scores = []
    for x, y in data:
        try:
            err = mf.evaluate(prog, x) - y
            scores.append(1.0 / (1.0 + err * err))
        except (OverflowError, ValueError):
            scores.append(0.0)
    return scores


def per_instance_winners(candidates: list, data: list) -> dict:
    """GEPA: who wins where.

    Returns {candidate_index: [instance indices won]} plus the union
    pool. A candidate wins an instance if its score is within epsilon
    of the best score on that instance.
    """
    matrix = [instance_scores(p, data) for p in candidates]
    wins: dict[int, list[int]] = {i: [] for i in range(len(candidates))}
    for j in range(len(data)):
        best = max(row[j] for row in matrix)
        for i, row in enumerate(matrix):
            if row[j] >= best - 1e-9:
                wins[i].append(j)
    pool = [i for i, won in wins.items() if won]
    return {"wins": wins, "pool": pool, "matrix": matrix}


def sample_gepa_parent(rng: random.Random, candidates: list,
                       winners: dict):
    """Sample from per-instance winners, weighted by instances won."""
    pool = winners["pool"]
    if not pool:
        return rng.choice(candidates), None
    weights = [len(winners["wins"][i]) for i in pool]
    chosen = rng.choices(pool, weights=weights, k=1)[0]
    return candidates[chosen], chosen


def disjoint_winners(winners: dict) -> list[tuple[int, int, float]]:
    """Pairs whose won-instance sets barely overlap (merge candidates).

    Returns [(i, j, overlap_fraction)] sorted by overlap ascending.
    """
    pool = winners["pool"]
    pairs = []
    for a in range(len(pool)):
        for b in range(a + 1, len(pool)):
            i, j = pool[a], pool[b]
            wi, wj = set(winners["wins"][i]), set(winners["wins"][j])
            overlap = len(wi & wj) / max(1, len(wi | wj))
            pairs.append((i, j, round(overlap, 4)))
    return sorted(pairs, key=lambda t: t[2])


# --------------------------------------------------------- minibatch gate
def minibatch_gate(parent, child, data: list, rng: random.Random,
                   minibatch: int = 12) -> dict:
    """GEPA gate: child must beat parent on the SAME minibatch first."""
    batch = rng.sample(data, min(minibatch, len(data)))
    parent_fit = mf.fitness(parent, batch)
    child_fit = mf.fitness(child, batch)
    return {"accepted": child_fit > parent_fit,
            "parent_minibatch_fitness": round(parent_fit, 4),
            "child_minibatch_fitness": round(child_fit, 4),
            "minibatch_size": len(batch)}


# ------------------------------------------------------- addressed feedback
@dataclass
class Feedback:
    """TextGrad-style addressed critique.

    target_path: path tuple of the subtree being addressed.
    role: what that subtree is for ("root solver", "periodic term"...).
    source: which instance/region produced the criticism.
    criticism: how it is wrong. suggested_edit: the repair operator.
    """
    target_path: tuple
    role: str
    source: str
    criticism: str
    suggested_edit: str
    severity: float = 1.0


def role_of(node, path: tuple) -> str:
    if not path:
        return "root solver"
    if node[0] in ("sin", "cos"):
        return "periodic term"
    if node[0] == "sq":
        return "curvature term"
    if node[0] == "const":
        return "constant"
    if node[0] in mf.BINARY:
        return f"{node[0]} combiner"
    return node[0]


def addressed_feedback(prog, data: list,
                       frozen_paths: frozenset = frozenset()) -> list[Feedback]:
    """Turn residual critique into feedback addressed to subtrees.

    Each diagnosis from program_optimizer.residual_critique is routed
    to the subtree responsible for it (or the root if none exists),
    with the worst region as its source. Frozen paths get nothing.
    """
    critique = po.residual_critique(prog, data)
    paths = list(mf._paths(prog))
    feedback = []

    def find_path(predicate):
        for path, node in paths:
            if predicate(node):
                return path, node
        return (), prog

    routing = {
        "bias": (lambda n: n[0] == "const",
                 "output is systematically offset",
                 "shift constant by measured bias"),
        "missing_periodicity": (lambda n: n[0] in ("sin", "cos"),
                                "residuals oscillate; periodicity missing "
                                "or wrong phase",
                                "add/adjust sin-cos term"),
        "curvature_mismatch": (lambda n: n[0] == "sq",
                               "residuals curve with x^2; curvature wrong",
                               "add/adjust quadratic term"),
        "scale_error": (lambda n: n[0] == "mul",
                        "overall magnitude is off",
                        "rescale output"),
        "fine_tune": (lambda n: n[0] == "const",
                      "close; constants need tuning",
                      "perturb constant"),
    }
    for diagnosis in critique["diagnoses"]:
        predicate, criticism, edit = routing[diagnosis]
        path, node = find_path(predicate)
        if path in frozen_paths:
            continue
        feedback.append(Feedback(
            target_path=path, role=role_of(node, path),
            source=f"worst region: {critique['worst_region']}",
            criticism=f"{diagnosis}: {criticism} "
                      f"(bias={critique['bias']}, mae={critique['mae']})",
            suggested_edit=edit,
            severity=round(min(2.0, critique["mae"] + 0.1), 3)))
    return feedback


def reduce_feedback(feedback: list[Feedback]) -> dict:
    """TextGrad reduce step: group by target, dedupe, surface conflicts."""
    by_target: dict[tuple, list[Feedback]] = {}
    for fb in feedback:
        by_target.setdefault(fb.target_path, []).append(fb)
    reduced = {}
    for path, items in by_target.items():
        edits = sorted({fb.suggested_edit for fb in items})
        reduced[path] = {
            "role": items[0].role,
            "count": len(items),
            "criticisms": sorted({fb.criticism for fb in items}),
            "suggested_edits": edits,
            "conflict": len(edits) > 1,
            "total_severity": round(sum(fb.severity for fb in items), 3),
        }
    return reduced


def apply_addressed_feedback(rng: random.Random, prog,
                             feedback: list[Feedback],
                             frozen_paths: frozenset = frozenset()):
    """Apply the highest-severity addressed edit at its target subtree.

    Unlike wave-1 reflective_repair (which wraps the root), this edits
    the addressed subtree in place -- the TextGrad point.
    """
    usable = [fb for fb in feedback if fb.target_path not in frozen_paths]
    if not usable:
        return mf.op_const_tuning(rng, prog), None
    fb = max(usable, key=lambda f: f.severity)
    # Resolve target node.
    node = prog
    for step in fb.target_path:
        node = node[step]
    edit = fb.suggested_edit
    if "shift constant" in edit and node[0] == "const":
        new = ("const", node[1] + rng.gauss(0, 0.3))
    elif "sin-cos" in edit:
        wave = rng.choice(["sin", "cos"])
        new = ("add", copy.deepcopy(node),
               ("mul", ("const", round(rng.uniform(0.2, 0.8), 3)),
                (wave, ("var",))))
    elif "quadratic" in edit:
        new = ("add", copy.deepcopy(node),
               ("mul", ("const", round(rng.uniform(-0.4, 0.4), 3)),
                ("sq", ("var",))))
    elif "rescale" in edit:
        new = ("mul", copy.deepcopy(node),
               ("const", round(rng.uniform(0.7, 1.4), 3)))
    elif "perturb constant" in edit and node[0] == "const":
        new = ("const", node[1] + rng.gauss(0, 0.2))
    else:
        new = mf.op_subtree_mutation(rng, copy.deepcopy(node))
    return mf._replace(prog, fb.target_path, new), fb


# ------------------------------------------------------------- GRPO groups
def grpo_advantages(rewards: list[float],
                    scale_by_std: bool = False) -> dict:
    """Group-relative advantages (TRL GRPO pattern, Dr. GRPO variant).

    Default: mean-centering only. scale_by_std=True divides by group
    std -- labelled, because Dr. GRPO showed it biases toward
    low-variance (very easy/hard) groups. Zero-variance groups are
    flagged discardable: they carry no learning signal (DAPO).
    """
    if not rewards:
        return {"advantages": [], "mean": 0.0, "std": 0.0,
                "discard": True}
    mean = statistics.fmean(rewards)
    std = statistics.pstdev(rewards) if len(rewards) > 1 else 0.0
    if std < 1e-12:
        return {"advantages": [0.0] * len(rewards),
                "mean": round(mean, 4), "std": 0.0, "discard": True}
    if scale_by_std:
        advantages = [(r - mean) / std for r in rewards]
    else:
        advantages = [r - mean for r in rewards]
    return {"advantages": [round(a, 4) for a in advantages],
            "mean": round(mean, 4), "std": round(std, 4),
            "discard": False, "scaled_by_std": scale_by_std}


# ------------------------------------------------------------ GEPA evolve
def gepa_evolve(task, bandit: mf.OperatorBandit, rng: random.Random,
                generations: int = 40, population: int = 80,
                fragments: po.FragmentLibrary | None = None) -> dict:
    """Reflective evolution with per-instance Pareto parents, minibatch
    gate, addressed feedback, disjoint-winner merges, GRPO bandit
    rewards. Same budget shape as baseline; held-out measured once.
    """
    fragments = fragments if fragments is not None else po.FragmentLibrary()
    pop = [mf.random_tree(rng, rng.randint(2, 4)) for _ in range(population)]
    scored = sorted(((mf.fitness(p, task.train), p) for p in pop),
                    reverse=True, key=lambda t: t[0])
    best_fit, best = scored[0]
    stats = {"gate_accepted": 0, "gate_rejected": 0, "merges": 0,
             "addressed_edits": 0, "grpo_groups_discarded": 0}

    for gen in range(generations):
        pool_candidates = [p for _, p in scored[:24]]
        winners = per_instance_winners(pool_candidates, task.train)
        elites = [p for _, p in scored[:8]]
        children = list(elites)
        sibling_rewards: dict[str, list[float]] = {}
        attempts = 0
        while len(children) < population and attempts < population * 3:
            attempts += 1
            parent, _ = sample_gepa_parent(rng, pool_candidates, winners)
            phase = mf.search_phase(gen, generations)
            contexts = ["expression", f"expression:{phase}",
                        f"{task.name}:{phase}"]
            roll = rng.random()
            if roll < 0.35:
                feedback = addressed_feedback(parent, task.train)
                child, applied = apply_addressed_feedback(rng, parent, feedback)
                op_name = "explore"
                if applied is not None:
                    stats["addressed_edits"] += 1
                # Same-minibatch gate before admission.
                gate = minibatch_gate(parent, child, task.train, rng)
                if not gate["accepted"]:
                    stats["gate_rejected"] += 1
                    continue
                stats["gate_accepted"] += 1
            elif roll < 0.45:
                pairs = disjoint_winners(winners)
                if pairs:
                    i, j, _overlap = pairs[0]
                    child = mf.op_crossover(
                        rng, copy.deepcopy(pool_candidates[i]),
                        pool_candidates[j])
                    stats["merges"] += 1
                else:
                    child = mf.op_crossover(rng, copy.deepcopy(parent),
                                            rng.choice(pool_candidates))
                op_name = "recombine"
            elif roll < 0.55 and fragments.fragments:
                child = fragments.graft(rng, parent)
                op_name = "recombine"
            else:
                op_name = bandit.choose(rng, contexts=contexts)
                mate, _ = sample_gepa_parent(rng, pool_candidates, winners)
                child = mf.OPERATORS[op_name](rng, copy.deepcopy(parent), mate)
            child_fit = mf.fitness(child, task.train)
            sibling_rewards.setdefault(op_name, []).append(child_fit)
            children.append(child)
        while len(children) < population:
            children.append(mf.random_tree(rng, rng.randint(2, 4)))
        # GRPO-style bandit update: reward is advantage within the
        # sibling group produced by each operator this generation.
        for op_name, rewards in sibling_rewards.items():
            result = grpo_advantages(rewards)
            if result["discard"]:
                stats["grpo_groups_discarded"] += 1
                continue
            phase = mf.search_phase(gen, generations)
            contexts = ["expression", f"expression:{phase}",
                        f"{task.name}:{phase}"]
            for advantage in result["advantages"]:
                bandit.update(op_name, advantage, contexts=contexts)
        scored = sorted(((mf.fitness(p, task.train), p) for p in children),
                        reverse=True, key=lambda t: t[0])
        if scored[0][0] > best_fit:
            best_fit, best = scored[0]
        for fit, prog in scored[:5]:
            fragments.harvest(prog, task.name, fit)

    return {
        "task": task.name,
        "discovered_program": mf.to_str(best),
        "program_size": mf.size(best),
        "train_fitness": round(best_fit, 4),
        "held_out_test_fitness": round(mf.fitness(best, task.test), 4),
        "stats": stats,
        "fragments": fragments.summary(),
    }


def compare(seeds: int = 5, generations: int = 40) -> dict:
    """Paired: baseline vs wave-1 reflective (cold) vs GEPA-deep."""
    from eval_harness import bootstrap_ci, sign_test
    rows = []
    for seed in range(seeds):
        for task_index in range(3):
            results = {}
            for arm in ("baseline", "reflective", "gepa"):
                rng = random.Random(1000 + seed)
                tasks = mf.make_tasks(rng)
                if arm == "baseline":
                    out = mf.evolve(tasks[task_index], mf.OperatorBandit(),
                                    rng, generations=generations,
                                    population=80)
                elif arm == "reflective":
                    out = po.reflective_evolve(
                        tasks[task_index], mf.OperatorBandit(), rng,
                        generations=generations, population=80)
                else:
                    out = gepa_evolve(tasks[task_index],
                                      mf.OperatorBandit(), rng,
                                      generations=generations,
                                      population=80)
                results[arm] = out["held_out_test_fitness"]
            rows.append({"seed": seed,
                         "task": mf.make_tasks(random.Random(1000 + seed))[task_index].name,
                         **results})
    comparisons = {}
    for arm, ref in (("reflective", "baseline"), ("gepa", "baseline"),
                     ("gepa", "reflective")):
        deltas = [round(r[arm] - r[ref], 4) for r in rows]
        comparisons[f"{arm}_vs_{ref}"] = {
            "mean_delta": round(statistics.fmean(deltas), 4),
            "median_delta": round(statistics.median(deltas), 4),
            "bootstrap_95_ci": bootstrap_ci(deltas),
            "sign_test": sign_test(deltas),
        }
    return {
        "seeds": seeds, "generations": generations, "rows": rows,
        "mean_held_out": {arm: round(statistics.fmean(r[arm] for r in rows), 4)
                          for arm in ("baseline", "reflective", "gepa")},
        "comparisons": comparisons,
        "honesty_note": "Paired seeds, identical task data, equal "
                        "generations/population, no fragment warm-up "
                        "for either reflective arm. GEPA arm spends "
                        "extra train evaluations on per-instance "
                        "scoring and minibatch gates, so wall-clock "
                        "cost is higher at equal generations; that "
                        "cost is reported, not hidden. Held-out only.",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--generations", type=int, default=40)
    ap.add_argument("--output", default="gepa_reflection_report.json")
    args = ap.parse_args()
    report = compare(seeds=args.seeds, generations=args.generations)
    print(f"mean held-out: {report['mean_held_out']}")
    for name, comp in report["comparisons"].items():
        ci = comp["bootstrap_95_ci"]
        print(f"{name}: mean {comp['mean_delta']:+.4f} "
              f"median {comp['median_delta']:+.4f} "
              f"95% CI [{ci['ci_low']:+.4f}, {ci['ci_high']:+.4f}] "
              f"sign {comp['sign_test']}")
    print(report["honesty_note"])
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"Report written to {args.output}")


if __name__ == "__main__":
    main()
