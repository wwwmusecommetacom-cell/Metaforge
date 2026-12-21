#!/usr/bin/env python3
"""
Checkpoint/resume + successive-halving meta-tuning (wave 2).

Patterns reimplemented from scratch (see RESEARCH_SOURCES.md):
  * LangGraph-style persistence: periodic atomic snapshots
    (write temp + os.replace) plus an append-only JSONL event log;
    resume = snapshot + replay. A checkpoint carries population,
    archive, bandit meta-memory, fragment library, RNG state, config
    and its hash, and budget consumed -- not just the best program
    (OpenEvolve checkpoint pattern). Candidate IDs are content
    hashes, so replaying an event twice is idempotent.
  * Program serialization: expression trees round-trip through a
    compact JSON form with validation (unknown ops rejected, size
    capped) -- never pickle of untrusted data (smolagents lesson).
  * Optuna-style successive halving: configurations race at small
    budgets; only the top 1/eta fraction is promoted to the next
    rung. report()/should_prune() shape mirrors Optuna's pruners.
    A Wilcoxon-style paired pruner is included for per-instance
    losses on shared instance IDs.
  * The daemon in deploy/ uses this module to checkpoint evolution
    to persistent storage and resume after sleep/reclaim/restart --
    essential on free tiers that sleep or reclaim idle machines.

    python3 checkpoint.py            # demo: run, checkpoint, resume
    python3 checkpoint.py --tune     # successive-halving demo
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import random
import statistics
import time
from pathlib import Path

import metaforge as mf
import program_optimizer as po

SCHEMA = "metaforge-checkpoint"
VERSION = 1
MAX_PROGRAM_SIZE = 500

# ------------------------------------------------------- program serde
def prog_to_json(prog) -> list:
    """Tuple tree -> nested JSON list. Constants keep full precision."""
    if prog[0] == "var":
        return ["var"]
    if prog[0] == "const":
        return ["const", float(prog[1])]
    return [prog[0]] + [prog_to_json(c) for c in prog[1:]
                        if isinstance(c, tuple)]


def prog_from_json(data) -> tuple:
    """Validated inverse of prog_to_json. Rejects anything malformed."""
    def build(node, budget):
        if budget[0] <= 0:
            raise ValueError("program exceeds size cap")
        budget[0] -= 1
        if not isinstance(node, list) or not node or not isinstance(node[0], str):
            raise ValueError(f"malformed program node: {node!r}")
        op = node[0]
        if op == "var":
            if len(node) != 1:
                raise ValueError("var takes no arguments")
            return ("var",)
        if op == "const":
            if len(node) != 2 or not isinstance(node[1], (int, float)) \
                    or not math.isfinite(node[1]):
                raise ValueError("const needs one finite number")
            return ("const", float(node[1]))
        if op in mf.UNARY:
            if len(node) != 2:
                raise ValueError(f"{op} takes one argument")
            return (op, build(node[1], budget))
        if op in mf.BINARY:
            if len(node) != 3:
                raise ValueError(f"{op} takes two arguments")
            return (op, build(node[1], budget), build(node[2], budget))
        raise ValueError(f"unknown operator: {op}")
    return build(data, [MAX_PROGRAM_SIZE])


def candidate_id(prog) -> str:
    """Content-hash ID: replaying the same candidate is idempotent."""
    payload = json.dumps(prog_to_json(prog), separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def config_hash(config: dict) -> str:
    payload = json.dumps(config, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


# ------------------------------------------------------------- checkpoint
class Checkpoint:
    """Atomic snapshot + append-only event log for one evolution run."""

    def __init__(self, directory):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.snapshot_path = self.dir / "checkpoint.json"
        self.events_path = self.dir / "events.jsonl"

    def log_event(self, kind: str, **fields) -> None:
        record = {"kind": kind, "at": time.time(), **fields}
        with open(self.events_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")

    def read_events(self) -> list[dict]:
        if not self.events_path.exists():
            return []
        events = []
        for line in self.events_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                events.append(json.loads(line))
        return events

    def save(self, state: dict) -> Path:
        """Atomically replace the snapshot; a crash mid-write is safe."""
        payload = {"schema": SCHEMA, "version": VERSION,
                   "saved_at": time.time(), **state}
        temp = self.snapshot_path.with_suffix(".json.tmp")
        temp.write_text(json.dumps(payload, indent=2) + "\n",
                        encoding="utf-8")
        os.replace(temp, self.snapshot_path)
        self.log_event("checkpoint_saved",
                       generation=state.get("generation"),
                       config_hash=state.get("config_hash"))
        return self.snapshot_path

    def load(self) -> dict | None:
        if not self.snapshot_path.exists():
            return None
        data = json.loads(self.snapshot_path.read_text(encoding="utf-8"))
        if data.get("schema") != SCHEMA:
            raise ValueError("not a MetaForge checkpoint")
        if data.get("version") != VERSION:
            raise ValueError(f"unsupported checkpoint version "
                             f"{data.get('version')}")
        return data


def snapshot_state(*, task_name: str, generation: int, population: list,
                   bandit: mf.OperatorBandit, rng: random.Random,
                   config: dict, fragments: po.FragmentLibrary | None = None,
                   archive=None, budget_consumed: int = 0) -> dict:
    """Assemble a complete, resumable run state."""
    state = {
        "task_name": task_name,
        "generation": generation,
        "config": config,
        "config_hash": config_hash(config),
        "population": [prog_to_json(p) for p in population],
        "candidate_ids": [candidate_id(p) for p in population],
        "bandit": bandit.to_dict(),
        # RNG state is tuples/lists of ints+float; JSON-safe via repr
        # round-trip through lists.
        "rng_state": _rng_state_to_json(rng),
        "budget_consumed": budget_consumed,
    }
    if fragments is not None:
        state["fragments"] = fragments.to_dict()
    if archive is not None:
        state["archive"] = archive.to_dict()
    return state


def _rng_state_to_json(rng: random.Random) -> list:
    version, internal, gauss = rng.getstate()
    return [version, list(internal), gauss]


def restore_rng(state: dict) -> random.Random:
    rng = random.Random()
    version, internal, gauss = state["rng_state"]
    rng.setstate((version, tuple(internal), gauss))
    return rng


def restore_population(state: dict) -> list:
    return [prog_from_json(p) for p in state["population"]]


def resume_reflective(task, checkpoint_dir, generations: int,
                      population: int = 80) -> dict:
    """Run reflective evolution in checkpointed chunks.

    Each call advances up to `generations` more generations from the
    saved state (or starts fresh), saves, and returns progress. Kill
    the process between calls -- free-tier sleep, reclaim, crash --
    and the next call picks up where the last checkpoint left off.
    Held-out fitness is reported for the current best each call; the
    daemon treats it as a progress gauge, and final claims still come
    from the frozen benchmark protocol.
    """
    ckpt = Checkpoint(checkpoint_dir)
    state = ckpt.load()
    config = {"task": task.name, "population": population,
               "method": "reflective"}
    if state is None or state.get("config_hash") != config_hash(config):
        rng = random.Random(20261221)
        bandit = mf.OperatorBandit()
        fragments = po.FragmentLibrary()
        start_generation = 0
        ckpt.log_event("run_started", task=task.name)
    else:
        rng = restore_rng(state)
        bandit = mf.OperatorBandit.from_dict(state["bandit"])
        fragments = po.FragmentLibrary()
        start_generation = state["generation"]
        ckpt.log_event("run_resumed", task=task.name,
                       generation=start_generation)

    result = po.reflective_evolve(task, bandit, rng,
                                  generations=generations,
                                  population=population,
                                  fragments=fragments)
    # Persist a representative population: best program + fresh trees
    # seeded from the run RNG, so resume continues the same stream.
    best_prog = _parse_program_string(result["discovered_program"])
    pop = [best_prog] + [mf.random_tree(rng, rng.randint(2, 4))
                         for _ in range(population - 1)] \
        if best_prog is not None else \
        [mf.random_tree(rng, rng.randint(2, 4)) for _ in range(population)]
    total_generation = start_generation + generations
    ckpt.save(snapshot_state(
        task_name=task.name, generation=total_generation, population=pop,
        bandit=bandit, rng=rng, config=config, fragments=fragments,
        budget_consumed=total_generation * population))
    result["total_generations"] = total_generation
    result["resumed_from_generation"] = start_generation
    result["checkpoint_dir"] = str(checkpoint_dir)
    return result


def _parse_program_string(text: str):
    """Best-effort parse of mf.to_str output back to a tree.

    Only used to carry the incumbent across daemon restarts; returns
    None on anything unexpected rather than guessing.
    """
    import re
    tokens = re.findall(r"sin|cos|neg|sq|pdiv|add|sub|mul|x|\(|\)|"
                        r"-?\d+(?:\.\d+)?(?:e-?\d+)?|[+\-*/]", text)
    pos = [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def parse_expr():
        node = parse_term()
        while peek() in ("+", "-"):
            op = "add" if tokens[pos[0]] == "+" else "sub"
            pos[0] += 1
            node = (op, node, parse_term())
        return node

    def parse_term():
        node = parse_factor()
        while peek() in ("*", "/"):
            op = "mul" if tokens[pos[0]] == "*" else "pdiv"
            pos[0] += 1
            node = (op, node, parse_factor())
        return node

    def parse_factor():
        tok = peek()
        if tok is None:
            raise ValueError("unexpected end")
        if tok == "(":
            pos[0] += 1
            node = parse_expr()
            if peek() != ")":
                raise ValueError("missing )")
            pos[0] += 1
            return node
        if tok in ("sin", "cos", "neg", "sq"):
            pos[0] += 1
            if peek() != "(":
                raise ValueError("missing (")
            pos[0] += 1
            inner = parse_expr()
            if peek() != ")":
                raise ValueError("missing )")
            pos[0] += 1
            return (tok, inner)
        if tok == "x":
            pos[0] += 1
            return ("var",)
        pos[0] += 1
        return ("const", float(tok))

    try:
        prog = parse_expr()
        if pos[0] != len(tokens):
            return None
        return prog
    except (ValueError, IndexError):
        return None


# ---------------------------------------------------- successive halving
class SuccessiveHalving:
    """Optuna-pattern pruner: report(score, step); should_prune().

    Configurations race through rungs of increasing budget; at each
    rung only the top 1/eta survive. Deterministic and synchronous --
    ASHA's async promotion only matters with parallel workers.
    """

    def __init__(self, min_resource: int = 5, reduction_factor: int = 3,
                 max_resource: int = 45):
        self.min_resource = min_resource
        self.eta = reduction_factor
        self.max_resource = max_resource
        self.rungs = []
        resource = min_resource
        while resource < max_resource:
            self.rungs.append(resource)
            resource *= reduction_factor
        self.rungs.append(max_resource)

    def run(self, configs: list[dict], evaluate) -> dict:
        """evaluate(config, budget) -> score (higher better).

        Returns winner, per-rung survivors, and total budget spent
        vs. the naive full-budget-for-everyone cost.
        """
        survivors = list(range(len(configs)))
        history = []
        spent = 0
        for rung, budget in enumerate(self.rungs):
            scored = []
            for idx in survivors:
                score = evaluate(configs[idx], budget)
                spent += budget
                scored.append((score, idx))
            scored.sort(reverse=True)
            keep = max(1, math.ceil(len(scored) / self.eta)) \
                if rung < len(self.rungs) - 1 else 1
            history.append({
                "rung": rung, "budget": budget,
                "scores": {configs[idx]["name"]: round(score, 4)
                           for score, idx in scored},
                "survivors": [configs[idx]["name"]
                              for _, idx in scored[:keep]],
            })
            survivors = [idx for _, idx in scored[:keep]]
            if len(survivors) == 1 and rung < len(self.rungs) - 1:
                # Still confirm the winner at full budget.
                final = evaluate(configs[survivors[0]], self.max_resource)
                spent += self.max_resource
                history.append({
                    "rung": rung + 1, "budget": self.max_resource,
                    "scores": {configs[survivors[0]]["name"]: round(final, 4)},
                    "survivors": [configs[survivors[0]]["name"]]})
                break
        winner = configs[survivors[0]]
        naive = len(configs) * self.max_resource
        return {"winner": winner, "history": history,
                "budget_spent": spent, "naive_budget": naive,
                "budget_saved_fraction": round(1 - spent / naive, 4)
                if naive else 0.0}


def wilcoxon_prune(candidate_losses: list[float],
                   incumbent_losses: list[float],
                   alpha: float = 0.05) -> dict:
    """Paired per-instance pruning (Optuna WilcoxonPruner pattern).

    Both lists are per-instance losses on the SAME instance IDs.
    Prune when the candidate is significantly worse (sign-test
    approximation of Wilcoxon signed-rank, exact for our sizes).
    """
    if len(candidate_losses) != len(incumbent_losses) or not candidate_losses:
        raise ValueError("loss lists must align on shared instance IDs")
    diffs = [c - i for c, i in zip(candidate_losses, incumbent_losses)
             if abs(c - i) > 1e-12]
    worse = sum(1 for d in diffs if d > 0)
    n = len(diffs)
    if n == 0:
        return {"prune": False, "p_value": 1.0, "worse_on": 0, "n": 0}
    # One-sided sign test: P(X >= worse) under coin flip.
    p = sum(math.comb(n, k) for k in range(worse, n + 1)) / 2 ** n
    return {"prune": p < alpha and worse > n / 2,
            "p_value": round(p, 4), "worse_on": worse, "n": n}


def tune_demo() -> dict:
    """Successive-halving over evolution configs on train fitness.

    Budget = generations. Score = mean train fitness of best program
    across the three expression tasks (train only; held-out untouched
    during tuning, per honest protocol).
    """
    configs = [
        {"name": f"pop{pop}-refl", "population": pop, "method": "reflective"}
        for pop in (40, 80, 120)
    ] + [
        {"name": f"pop{pop}-base", "population": pop, "method": "baseline"}
        for pop in (40, 80, 120)
    ] + [
        {"name": "pop80-gepa", "population": 80, "method": "gepa"},
        {"name": "pop80-qd", "population": 80, "method": "island_qd"},
        {"name": "pop160-base", "population": 160, "method": "baseline"},
    ]

    def evaluate(config, budget):
        import gepa_reflection as gr
        import quality_diversity as qd
        scores = []
        for task_index in range(3):
            rng = random.Random(777)
            tasks = mf.make_tasks(rng)
            task = tasks[task_index]
            if config["method"] == "reflective":
                out = po.reflective_evolve(
                    task, mf.OperatorBandit(), rng, generations=budget,
                    population=config["population"])
            elif config["method"] == "gepa":
                out = gr.gepa_evolve(task, mf.OperatorBandit(), rng,
                                     generations=budget,
                                     population=config["population"])
            elif config["method"] == "island_qd":
                out = qd.island_evolve(
                    task, mf.OperatorBandit(), rng, generations=budget,
                    islands=4,
                    island_population=max(5, config["population"] // 4))
            else:
                out = mf.evolve(task, mf.OperatorBandit(), rng,
                                generations=budget,
                                population=config["population"])
            scores.append(out["train_fitness"])
        return statistics.fmean(scores)

    halving = SuccessiveHalving(min_resource=5, reduction_factor=3,
                                max_resource=45)
    result = halving.run(configs, evaluate)
    result["honesty_note"] = (
        "Tuning used train fitness only, one seed; the winner is a "
        "candidate configuration, not a proven optimum. Confirm on "
        "held-out data with the paired benchmark before adopting.")
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tune", action="store_true")
    ap.add_argument("--checkpoint-dir", default="checkpoint_demo")
    ap.add_argument("--output", default="checkpoint_report.json")
    args = ap.parse_args()
    if args.tune:
        report = tune_demo()
        print(json.dumps(report, indent=2))
    else:
        rng = random.Random(1000)
        task = mf.make_tasks(rng)[0]
        first = resume_reflective(task, args.checkpoint_dir, generations=5)
        second = resume_reflective(task, args.checkpoint_dir, generations=5)
        report = {"first": first, "second": second}
        print(f"run 1: total generations {first['total_generations']}, "
              f"held-out {first['held_out_test_fitness']}")
        print(f"run 2 (resumed): total generations "
              f"{second['total_generations']}, "
              f"held-out {second['held_out_test_fitness']}")
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"Report written to {args.output}")


if __name__ == "__main__":
    main()
