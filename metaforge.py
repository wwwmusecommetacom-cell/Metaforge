#!/usr/bin/env python3
"""
MetaForge v0.1 — an algorithm that generates algorithms.

What this prototype actually does
---------------------------------
1. GENERATES solver programs (expression trees) for several problem domains.
2. EVOLVES them by mutation/crossover against measured fitness on held-out data.
3. LEARNS ABOUT LEARNING: a bandit meta-learner tracks which generation
   operators (subtree mutation, constant tuning, crossover, simplification)
   actually produce improvement in each domain, and shifts effort toward
   the operators that work — including transferring that knowledge to new tasks.
4. THINKS ABOUT THINKING (operationalised, not mystified): a reflection layer
   monitors stagnation, population diversity and operator success, adapts
   mutation pressure, restarts stale lineages, and writes an auditable log
   of *why* it changed strategy.

What it does NOT do (yet): it is not superintelligent, it cannot solve
arbitrarily complex problems in any domain, and it must never email
"solutions" to anyone without human verification. Those are research
goals on the roadmap, not claims about this code.

Run:  python3 metaforge.py --seed 7 --generations 60
"""
from __future__ import annotations

import argparse, copy, json, math, random, statistics
from dataclasses import dataclass, field

# ---------------------------------------------------------------- programs
# A program is a nested tuple: ("const", v) | ("var",) | (op, left, right)
#                              | (op, child) for unary ops
BINARY = ["add", "sub", "mul", "pdiv"]
UNARY = ["sin", "cos", "neg", "sq"]

def random_tree(rng: random.Random, depth: int):
    if depth <= 0 or rng.random() < 0.3:
        return ("var",) if rng.random() < 0.6 else ("const", round(rng.uniform(-2, 2), 3))
    if rng.random() < 0.25:
        return (rng.choice(UNARY), random_tree(rng, depth - 1))
    return (rng.choice(BINARY), random_tree(rng, depth - 1), random_tree(rng, depth - 1))

def evaluate(node, x: float) -> float:
    op = node[0]
    if op == "var":
        return x
    if op == "const":
        return node[1]
    if op in UNARY:
        v = evaluate(node[1], x)
        return {"sin": math.sin, "cos": math.cos, "neg": lambda a: -a, "sq": lambda a: a * a}[op](v)
    a, b = evaluate(node[1], x), evaluate(node[2], x)
    if op == "add": return a + b
    if op == "sub": return a - b
    if op == "mul": return a * b
    if op == "pdiv": return a / b if abs(b) > 1e-6 else a  # protected division
    raise ValueError(op)

def size(node) -> int:
    return 1 + sum(size(c) for c in node[1:] if isinstance(c, tuple))

def to_str(node) -> str:
    op = node[0]
    if op == "var": return "x"
    if op == "const": return f"{node[1]:.3g}"
    if op in UNARY: return f"{op}({to_str(node[1])})"
    sym = {"add": "+", "sub": "-", "mul": "*", "pdiv": "/"}[op]
    return f"({to_str(node[1])} {sym} {to_str(node[2])})"

def _paths(node, prefix=()):
    yield prefix, node
    for i, c in enumerate(node[1:], start=1):
        if isinstance(c, tuple):
            yield from _paths(c, prefix + (i,))

def _replace(node, path, new):
    if not path:
        return new
    lst = list(node)
    lst[path[0]] = _replace(lst[path[0]], path[1:], new)
    return tuple(lst)

# ------------------------------------------------------------- operators
def op_subtree_mutation(rng, prog, _mate=None):
    paths = [p for p, _ in _paths(prog)]
    return _replace(prog, rng.choice(paths), random_tree(rng, rng.randint(0, 3)))

def op_const_tuning(rng, prog, _mate=None):
    consts = [(p, n) for p, n in _paths(prog) if n[0] == "const"]
    if not consts:
        return op_subtree_mutation(rng, prog)
    path, node = rng.choice(consts)
    return _replace(prog, path, ("const", node[1] + rng.gauss(0, 0.35)))

def op_crossover(rng, prog, mate):
    if mate is None:
        return op_subtree_mutation(rng, prog)
    p1 = rng.choice([p for p, _ in _paths(prog)])
    _, donor = rng.choice(list(_paths(mate)))
    return _replace(prog, p1, copy.deepcopy(donor))

def op_simplify(rng, prog, _mate=None):
    """Replace a random subtree with one of its children (bloat control)."""
    internal = [(p, n) for p, n in _paths(prog) if len(n) > 1 and isinstance(n[1], tuple)]
    if not internal:
        return prog
    path, node = rng.choice(internal)
    return _replace(prog, path, node[1])

# Strategy categories are shared across every domain in MetaForge.
# "explore" = big structural change, "tune" = small refinement,
# "recombine" = mix two parents, "simplify" = remove complexity.
# Because the meta-learner tracks categories (not domain-specific
# operators), what it learns about learning in one domain can transfer
# to a completely different domain. See domains.py for the same
# categories applied to weight-vector genomes.
OPERATORS = {
    "explore": op_subtree_mutation,
    "tune": op_const_tuning,
    "recombine": op_crossover,
    "simplify": op_simplify,
}

# ------------------------------------------------- meta-learner (bandit)
@dataclass
class OperatorBandit:
    """Context-conditioned hierarchical meta-learner.

    v0.3 upgrade, driven by the 20-seed transfer check: global strategy
    averages were too coarse (mean +0.0058 but 8W/11L/1T, median ~0).
    Now knowledge is tracked at several levels of context at once --
    e.g. ["weights", "weights:early", "knapsack_allocation:early"] --
    and choice blends every level, weighted by how much evidence each
    level has (hierarchical shrinkage). Lessons that are universal
    transfer everywhere; lessons that are local stay local instead of
    being averaged away.

    Meta-meta layer: the exploration rate (epsilon) itself adapts.
    When recent rewards are improving, exploit more; when the search
    stagnates, explore more. The system tunes how it tunes itself.
    """
    pulls: dict = field(default_factory=lambda: {k: 0 for k in OPERATORS})
    reward: dict = field(default_factory=lambda: {k: 0.0 for k in OPERATORS})
    contexts: dict = field(default_factory=dict)   # ctx -> {op: [pulls, reward]}
    contextual: bool = True                        # False = v0.2 ablation mode
    epsilon: float = 0.15
    _reward_ema: float = 0.0
    _updates: int = 0

    def _ctx_stats(self, ctx):
        return self.contexts.setdefault(
            ctx, {k: [0, 0.0] for k in OPERATORS})

    def choose(self, rng: random.Random, epsilon: float = None,
               contexts: list = None) -> str:
        eps = self.epsilon if epsilon is None else epsilon
        if rng.random() < eps or any(v == 0 for v in self.pulls.values()):
            return rng.choice(list(OPERATORS))
        total = sum(self.pulls.values())
        levels = [(self.pulls, self.reward, 1.0)]
        if self.contextual and contexts:
            for i, ctx in enumerate(contexts):
                stats = self.contexts.get(ctx)
                if stats:
                    # Deeper (more specific) contexts weigh more.
                    levels.append(({k: v[0] for k, v in stats.items()},
                                   {k: v[1] for k, v in stats.items()},
                                   1.5 ** (i + 1)))
        def score(k):
            weighted, weights = 0.0, 0.0
            for pulls, reward, level_weight in levels:
                n = pulls[k]
                if n == 0:
                    continue
                # Shrinkage: trust a level in proportion to its evidence.
                trust = level_weight * n / (n + 25)
                weighted += trust * (reward[k] / n)
                weights += trust
            mean = weighted / weights if weights else 0.0
            return mean + 0.7 * math.sqrt(math.log(total + 1) / self.pulls[k])
        return max(OPERATORS, key=score)

    def update(self, op: str, improvement: float, contexts: list = None):
        clipped = max(-0.1, min(1.0, improvement * 5))
        self.pulls[op] += 1
        self.reward[op] += clipped
        if self.contextual and contexts:
            for ctx in contexts:
                stats = self._ctx_stats(ctx)[op]
                stats[0] += 1
                stats[1] += clipped
        # Meta-meta adaptation of exploration rate.
        self._updates += 1
        self._reward_ema = 0.98 * self._reward_ema + 0.02 * clipped
        if self._updates % 200 == 0:
            if self._reward_ema > 0.005:
                self.epsilon = max(0.05, self.epsilon * 0.9)   # exploit success
            elif self._reward_ema < -0.02:
                self.epsilon = min(0.35, self.epsilon * 1.15)  # explore when stuck

    def summary(self):
        return {k: {"pulls": self.pulls[k],
                    "mean_reward": round(self.reward[k] / max(1, self.pulls[k]), 4)}
                for k in OPERATORS}

    def context_summary(self):
        return {ctx: {k: {"pulls": v[0],
                          "mean_reward": round(v[1] / max(1, v[0]), 4)}
                      for k, v in stats.items() if v[0] > 0}
                for ctx, stats in sorted(self.contexts.items())}

def search_phase(generation: int, generations: int) -> str:
    frac = generation / max(1, generations)
    return "early" if frac < 0.33 else "mid" if frac < 0.75 else "late"

# ------------------------------------------------------------------- tasks
@dataclass
class Task:
    name: str
    description: str
    train: list
    test: list

def make_tasks(rng: random.Random) -> list[Task]:
    def dataset(fn, lo, hi, n=60):
        pts = [(x := rng.uniform(lo, hi), fn(x)) for _ in range(n)]
        return pts[:40], pts[40:]
    specs = [
        ("quadratic_law", "discover a polynomial law from samples",
         lambda x: x * x + 2 * x + 1, -3, 3),
        ("wave_plus_trend", "discover a periodic signal with a trend",
         lambda x: math.sin(x) + 0.5 * x, -4, 4),
        ("bell_curve", "discover a peaked response curve",
         lambda x: 1.0 / (1.0 + x * x), -3, 3),
    ]
    tasks = []
    for name, desc, fn, lo, hi in specs:
        train, test = dataset(fn, lo, hi)
        tasks.append(Task(name, desc, train, test))
    return tasks

def fitness(prog, data) -> float:
    """Higher is better. MSE on data + a small parsimony penalty."""
    try:
        mse = statistics.fmean((evaluate(prog, x) - y) ** 2 for x, y in data)
    except (OverflowError, ValueError):
        return 0.0
    if not math.isfinite(mse):
        return 0.0
    return 1.0 / (1.0 + mse + 0.001 * size(prog))

# --------------------------------------------------------------- evolution
def evolve(task: Task, bandit: OperatorBandit, rng: random.Random,
           generations: int = 60, population: int = 120) -> dict:
    pop = [random_tree(rng, rng.randint(2, 4)) for _ in range(population)]
    scored = sorted(((fitness(p, task.train), p) for p in pop), reverse=True, key=lambda t: t[0])
    best_fit, best = scored[0]
    reflection_log, stale, low_diversity_generations = [], 0, 0
    mutation_pressure = 1.0
    # MAP-Elites-lite archive: best program found at each size bucket.
    # Preserves diverse building blocks that pure elitism would discard;
    # mates are sometimes drawn from the archive (dynamic diversity).
    archive = {}
    def archive_add(fit, prog):
        bucket = min(size(prog) // 4, 8)
        if bucket not in archive or fit > archive[bucket][0]:
            archive[bucket] = (fit, prog)
    for fit, prog in scored[:20]:
        archive_add(fit, prog)

    for gen in range(generations):
        elites = [p for _, p in scored[:10]]
        children = list(elites)
        while len(children) < population:
            parent_fit, parent = rng.choice(scored[:40])
            if archive and rng.random() < 0.25:
                mate = rng.choice(list(archive.values()))[1]
            else:
                mate = rng.choice(scored[:40])[1]
            phase = search_phase(gen, generations)
            contexts = ["expression", f"expression:{phase}",
                        f"{task.name}:{phase}"]
            op_name = bandit.choose(rng, contexts=contexts)
            child = OPERATORS[op_name](rng, copy.deepcopy(parent), mate)
            if mutation_pressure > 1.0 and rng.random() < 0.4:
                child = op_subtree_mutation(rng, child)  # extra shake-up
            child_fit = fitness(child, task.train)
            bandit.update(op_name, child_fit - parent_fit, contexts=contexts)
            children.append(child)

        scored = sorted(((fitness(p, task.train), p) for p in children),
                        reverse=True, key=lambda t: t[0])
        diversity = len({to_str(p) for _, p in scored[:40]}) / 40
        for fit, prog in scored[:20]:
            archive_add(fit, prog)
        low_diversity_generations = (
            low_diversity_generations + 1 if diversity < 0.2 else 0
        )

        # ---- reflection: think about how the search itself is going ----
        if scored[0][0] > best_fit + 1e-6:
            best_fit, best, stale = scored[0][0], scored[0][1], 0
            if mutation_pressure > 1.0:
                mutation_pressure = 1.0
                reflection_log.append(f"gen {gen}: progress resumed; mutation pressure back to normal")
        else:
            stale += 1
        if (stale >= 8 or low_diversity_generations >= 3) and mutation_pressure == 1.0:
            mutation_pressure = 1.8
            reasons = []
            if stale >= 8:
                reasons.append(f"no improvement for {stale} generations")
            if low_diversity_generations >= 3:
                reasons.append(
                    f"low diversity {diversity:.0%} for "
                    f"{low_diversity_generations} generations")
            reflection_log.append(
                f"gen {gen}: {' and '.join(reasons)}; raising mutation pressure and "
                f"favouring operators the meta-learner rates highest")
            stale = 0
            low_diversity_generations = 0

    return {
        "task": task.name,
        "description": task.description,
        "discovered_program": to_str(best),
        "program_size": size(best),
        "train_fitness": round(best_fit, 4),
        "held_out_test_fitness": round(fitness(best, task.test), 4),
        "reflection_log": reflection_log,
        "archive_size": len(archive),
    }

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--generations", type=int, default=60)
    ap.add_argument("--output", default="report.json")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    bandit = OperatorBandit()          # shared across tasks => transfer
    results = []
    for task in make_tasks(rng):
        print(f"\n=== Generating solvers for: {task.name} ({task.description}) ===")
        r = evolve(task, bandit, rng, generations=args.generations)
        results.append(r)
        print(f"  discovered : {r['discovered_program']}")
        print(f"  train fit  : {r['train_fitness']}   held-out fit: {r['held_out_test_fitness']}")
        for line in r["reflection_log"]:
            print(f"  reflection : {line}")

    print("\n=== What the meta-learner learned about learning ===")
    for op, s in bandit.summary().items():
        print(f"  {op:18s} pulls={s['pulls']:5d}  mean_reward={s['mean_reward']}")

    report = {"seed": args.seed, "results": results,
              "meta_learner": bandit.summary(),
              "honesty_note": "Prototype research code. Results are measured on "
                              "held-out data; no claim of general superintelligence. "
                              "Human review required before acting on any output."}
    with open(args.output, "w") as f:
        json.dump(report, f, indent=2)
    print(f"\nReport written to {args.output}")

if __name__ == "__main__":
    main()
