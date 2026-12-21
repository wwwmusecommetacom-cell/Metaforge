#!/usr/bin/env python3
"""
Dynamic curriculum: the system generates its own training tasks and
adapts their difficulty to the solver's current ability — everything
dynamic, everything meta.

A task generator proposes problems at a difficulty level; after each
round, difficulty rises when the solver succeeds too easily and falls
when it is overwhelmed, targeting the zone where learning is fastest
(~75% of optimum). Solver and curriculum co-adapt: an arms race
between problem-maker and problem-solver, run automatically.

    python3 curriculum.py --rounds 8
"""
from __future__ import annotations

import argparse, json, math, random

from domains import evolve_weights, make_grid_planning, make_knapsack
from metaforge import OperatorBandit, Task, evolve


class DifficultyAdapter:
    """Adjusts difficulty toward a target solver fitness."""

    def __init__(self, difficulty: float = 0.3, target: float = 0.75,
                 step: float = 0.12):
        self.difficulty = difficulty
        self.target = target
        self.step = step
        self.history = []

    def update(self, solver_fitness: float) -> float:
        error = solver_fitness - self.target
        self.difficulty = min(1.0, max(0.0,
                                       self.difficulty + self.step * error * 2))
        self.history.append({"solver_fitness": round(solver_fitness, 4),
                             "difficulty": round(self.difficulty, 4)})
        return self.difficulty


def make_wave_task(rng: random.Random, difficulty: float) -> Task:
    """Expression task whose complexity scales with difficulty:
    higher frequency, extra harmonics, wider domain."""
    freq = 0.5 + 2.5 * difficulty
    amp2 = difficulty
    span = 3 + 3 * difficulty
    def fn(x):
        return math.sin(freq * x) + amp2 * math.sin(2 * freq * x + 1.0) + 0.3 * x
    pts = [(x := rng.uniform(-span, span), fn(x)) for _ in range(60)]
    return Task(f"wave_difficulty_{difficulty:.2f}",
                f"generated wave task (difficulty {difficulty:.2f})",
                pts[:40], pts[40:])

def make_polynomial_task(rng: random.Random, difficulty: float) -> Task:
    """Expression task that combines polynomial degree and noise with difficulty."""
    degree = 2 + int(difficulty * 4)
    span = 2 + 2 * difficulty
    noise = 0.02 + 0.08 * difficulty
    coefficients = [rng.uniform(-1.5, 1.5) for _ in range(degree)]

    def fn(x):
        value = sum(coefficient * (x ** power)
                    for power, coefficient in enumerate(coefficients))
        value += rng.gauss(0.0, noise)
        return value

    pts = [(x := rng.uniform(-span, span), fn(x)) for _ in range(60)]
    return Task(f"polynomial_difficulty_{difficulty:.2f}",
                f"generated polynomial task (degree {degree}, difficulty {difficulty:.2f})",
                pts[:40], pts[40:])


def run_curriculum(seed: int = 7, rounds: int = 8,
                   generations: int = 35) -> dict:
    rng = random.Random(seed)
    bandit = OperatorBandit()          # persists across the whole curriculum
    adapter = DifficultyAdapter()
    log = []
    for round_no in range(rounds):
        task = (make_polynomial_task(rng, adapter.difficulty)
                if round_no % 2 else
                make_wave_task(rng, adapter.difficulty))
        result = evolve(task, bandit, rng, generations=generations)
        fitness = result["held_out_test_fitness"]
        log.append({"round": round_no,
                    "difficulty": round(adapter.difficulty, 3),
                    "held_out_fitness": fitness,
                    "discovered": result["discovered_program"]})
        print(f"round {round_no}: difficulty={adapter.difficulty:.2f} "
              f"held-out={fitness}")
        adapter.update(fitness)
    return {"seed": seed, "rounds": log,
            "final_difficulty": round(adapter.difficulty, 3),
            "meta_learner": bandit.summary(),
            "contexts_learned": sorted(bandit.context_summary())}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--rounds", type=int, default=8)
    ap.add_argument("--generations", type=int, default=35)
    args = ap.parse_args()
    report = run_curriculum(args.seed, args.rounds, args.generations)
    with open("curriculum.json", "w") as f:
        json.dump(report, f, indent=2)
    print(f"final difficulty reached: {report['final_difficulty']}")
    print("wrote curriculum.json")


if __name__ == "__main__":
    main()
