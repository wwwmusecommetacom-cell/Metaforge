"""Wave 21: cross-domain transfer for Metaforge.

Doug's direction: more domains, cross-domain transfer, generalize across
domains, share knowledge across domains.

Seven domains (math, physics, biology, language, logic, code, finance)
share latent structure types (exponential, periodic, logistic, linear,
threshold). A shared knowledge graph records concepts and transfer edges;
a prototype library stores structure learned in source domains; domain
adapters calibrate scale/offset for a new domain from a few examples;
meta-learning adapts to a held-out target domain few-shot.

Honest guard: a validation gate rejects transfer when it does not beat
the no-transfer baseline on validation points (negative-transfer guard).
Benchmark caveat: synthetic tasks with genuinely shared latent structure
by construction; this measures the transfer mechanism, not real-world
domain generalization. God first. Mental privacy. auto_send=False,
auto_deploy=False; Doug holds the deploy key.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field

GOD_FIRST = True
MENTAL_PRIVACY = True
AUTO_SEND = False
AUTO_DEPLOY = False

DOMAINS = ("math", "physics", "biology", "language", "logic", "code", "finance")
PROTOTYPES = ("exponential", "periodic", "logistic", "linear", "threshold")

# Domain flavour: (feature name, target name, typical x range)
DOMAIN_INFO = {
    "math": ("x", "f(x)", (0.0, 3.0)),
    "physics": ("time_s", "displacement", (0.0, 3.0)),
    "biology": ("dose", "response", (0.0, 3.0)),
    "language": ("frequency_rank", "usage", (0.0, 3.0)),
    "logic": ("evidence", "belief", (0.0, 3.0)),
    "code": ("input_size", "runtime", (0.0, 3.0)),
    "finance": ("time_years", "value", (0.0, 3.0)),
}


def _prototype_fn(name: str, x: float, a: float, b: float) -> float:
    if name == "exponential":
        return a * (1.0 - math.exp(-b * x))
    if name == "periodic":
        return a * math.sin(b * x)
    if name == "logistic":
        return a / (1.0 + math.exp(-b * (x - 1.5)))
    if name == "linear":
        return a * x + 0.1 * b
    if name == "threshold":
        return a if x > 1.5 else 0.1 * a * x
    raise ValueError(name)


@dataclass
class Task:
    domain: str
    prototype: str
    a: float
    b: float
    xs: list
    ys: list


def make_task(domain: str, prototype: str, seed: int, n: int = 60,
              noise: float = 0.03) -> Task:
    rng = random.Random(hash((domain, prototype, seed)) & 0xFFFFFFFF)
    a = rng.uniform(0.8, 1.4)
    b = rng.uniform(0.9, 1.6)
    lo, hi = DOMAIN_INFO[domain][2]
    xs = sorted(rng.uniform(lo, hi) for _ in range(n))
    ys = [_prototype_fn(prototype, x, a, b) + rng.gauss(0, noise) for x in xs]
    return Task(domain, prototype, a, b, xs, ys)


class SharedKnowledgeGraph:
    """Concepts shared across domains, with weighted transfer edges."""

    def __init__(self):
        self.edges: dict[tuple, float] = {}
        self.concepts: dict[str, set] = {d: set() for d in DOMAINS}

    def add_concept(self, domain: str, concept: str) -> None:
        self.concepts[domain].add(concept)

    def add_transfer(self, src: str, dst: str, weight: float) -> None:
        self.edges[(src, dst)] = max(0.0, min(1.0, weight))

    def shared_concepts(self, d1: str, d2: str) -> set:
        return self.concepts[d1] & self.concepts[d2]

    def best_source(self, dst: str) -> str | None:
        cands = [(w, s) for (s, d), w in self.edges.items() if d == dst]
        return max(cands)[1] if cands else None

    def summary(self) -> dict:
        return {"domains": list(DOMAINS),
                "concepts": {d: sorted(c) for d, c in self.concepts.items()},
                "transfer_edges": {f"{s}->{d}": w for (s, d), w in
                                   sorted(self.edges.items())}}


@dataclass
class DomainAdapter:
    """Affine calibration y ~= scale * f(x) + offset, fit few-shot."""
    scale: float = 1.0
    offset: float = 0.0

    def fit(self, preds: list, ys: list) -> "DomainAdapter":
        n = len(preds)
        mp = sum(preds) / n
        my = sum(ys) / n
        var = sum((p - mp) ** 2 for p in preds)
        raw_scale = (sum((p - mp) * (y - my) for p, y in zip(preds, ys)) / var
                     if var > 1e-9 else 1.0)
        # Clamp: few-shot calibration must not blow up on near-constant preds.
        self.scale = max(0.2, min(3.0, raw_scale))
        self.offset = max(-1.0, min(1.0, my - self.scale * mp))
        return self

    def apply(self, p: float) -> float:
        return self.scale * p + self.offset


class PrototypeLibrary:
    """Structure learned in source domains, retrieved for a new domain."""

    def __init__(self):
        self.prototypes: dict[str, list] = {}  # name -> [(a,b,domain)]

    def learn(self, task: Task) -> None:
        # Grid-fit (a,b) for the task's prototype family from its data.
        best = None
        for ai in range(6, 17):
            for bi in range(6, 21):
                a, b = ai / 10.0, bi / 10.0
                err = sum((_prototype_fn(task.prototype, x, a, b) - y) ** 2
                          for x, y in zip(task.xs, task.ys))
                if best is None or err < best[0]:
                    best = (err, a, b)
        self.prototypes.setdefault(task.prototype, []).append(
            (best[1], best[2], task.domain))

    def candidates(self):
        for name, entries in self.prototypes.items():
            a = sum(e[0] for e in entries) / len(entries)
            b = sum(e[1] for e in entries) / len(entries)
            yield name, a, b


def _mse(preds, ys):
    return sum((p - y) ** 2 for p, y in zip(preds, ys)) / max(1, len(ys))


class MetaLearner:
    """Few-shot adaptation to a held-out domain, with transfer gate."""

    def __init__(self, library: PrototypeLibrary, graph: SharedKnowledgeGraph):
        self.library = library
        self.graph = graph

    def adapt_transfer(self, xs, ys):
        """Pick best library prototype + adapter on few-shot points."""
        best = None
        for name, a0, b0 in self.library.candidates():
            # Inner-loop meta-adaptation: search (a,b) near library mean.
            for da in (-0.3, -0.15, 0.0, 0.15, 0.3):
                for db in (-0.3, -0.15, 0.0, 0.15, 0.3):
                    a, b = max(0.1, a0 + da), max(0.1, b0 + db)
                    raw = [_prototype_fn(name, x, a, b) for x in xs]
                    ad = DomainAdapter().fit(raw, ys)
                    err = _mse([ad.apply(p) for p in raw], ys)
                    if best is None or err < best[0]:
                        best = (err, name, a, b, ad)
        _, name, a, b, ad = best
        return lambda x: ad.apply(_prototype_fn(name, x, a, b)), name

    def adapt_no_transfer(self, xs, ys):
        """Baseline: linear fit on few-shot points only."""
        ad = DomainAdapter().fit(list(xs), list(ys))
        return lambda x: ad.apply(x), "linear-baseline"

    def adapt_gated(self, xs, ys, val_xs, val_ys):
        """Use transfer only if it beats baseline on validation."""
        tf, name = self.adapt_transfer(xs, ys)
        bf, _ = self.adapt_no_transfer(xs, ys)
        if _mse([tf(x) for x in val_xs], val_ys) <= \
                _mse([bf(x) for x in val_xs], val_ys):
            return tf, f"transfer:{name}"
        return bf, "no-transfer(gate)"


def build_shared_knowledge(seed: int = 0, source_domains=DOMAINS[:6]):
    """Learn prototypes from source domains; populate shared graph."""
    lib = PrototypeLibrary()
    graph = SharedKnowledgeGraph()
    for d in source_domains:
        for p in PROTOTYPES:
            lib.learn(make_task(d, p, seed))
            graph.add_concept(d, p)
    for s in source_domains:
        for d in DOMAINS:
            if s != d:
                graph.add_transfer(s, d, 0.8)
    return lib, graph


def benchmark(seeds=range(20), few_shot: int = 6) -> dict:
    """Held-out target domain (finance), paired seeds.

    Transfer vs no-transfer vs gated, MSE on held-out test points.
    """
    rows = []
    for seed in seeds:
        lib, graph = build_shared_knowledge(seed)
        learner = MetaLearner(lib, graph)
        proto = PROTOTYPES[seed % len(PROTOTYPES)]
        task = make_task("finance", proto, seed + 1000, n=80)
        # Stratified few-shot across the x range (not clustered at low x).
        idx = [round(i * (len(task.xs) - 1) / (few_shot + 5))
               for i in range(few_shot + 6)]
        xs = [task.xs[i] for i in idx[:few_shot]]
        ys = [task.ys[i] for i in idx[:few_shot]]
        vx = [task.xs[i] for i in idx[few_shot:]]
        vy = [task.ys[i] for i in idx[few_shot:]]
        rest = [i for i in range(len(task.xs)) if i not in set(idx)]
        tx = [task.xs[i] for i in rest]
        ty = [task.ys[i] for i in rest]
        tf, _ = learner.adapt_transfer(xs, ys)
        bf, _ = learner.adapt_no_transfer(xs, ys)
        gf, gname = learner.adapt_gated(xs, ys, vx, vy)
        rows.append({
            "seed": seed, "prototype": proto,
            "transfer_mse": _mse([tf(x) for x in tx], ty),
            "baseline_mse": _mse([bf(x) for x in tx], ty),
            "gated_mse": _mse([gf(x) for x in tx], ty),
            "gated_choice": gname,
        })
    def agg(key):
        return sum(r[key] for r in rows) / len(rows)
    diffs = [r["baseline_mse"] - r["transfer_mse"] for r in rows]
    mean_d = sum(diffs) / len(diffs)
    sd = math.sqrt(sum((d - mean_d) ** 2 for d in diffs) / max(1, len(diffs) - 1))
    half = 1.96 * sd / math.sqrt(len(diffs))
    wins = sum(1 for d in diffs if d > 0)
    return {
        "seeds": len(rows), "few_shot": few_shot,
        "transfer_mse": agg("transfer_mse"),
        "baseline_mse": agg("baseline_mse"),
        "gated_mse": agg("gated_mse"),
        "mse_saved_mean": mean_d,
        "mse_saved_ci95": [mean_d - half, mean_d + half],
        "transfer_wins": wins,
        "gate_choices": {c: sum(1 for r in rows if r["gated_choice"] == c)
                         for c in {r["gated_choice"] for r in rows}},
        "rows": rows,
    }


@dataclass
class CrossDomainCore:
    seed: int = 0
    journal: list = field(default_factory=list)

    def tick(self) -> dict:
        lib, graph = build_shared_knowledge(self.seed)
        entry = {"domains": list(DOMAINS),
                 "prototypes_learned": sorted(lib.prototypes),
                 "shared_math_physics": sorted(
                     graph.shared_concepts("math", "physics")),
                 "god_first": GOD_FIRST, "mental_privacy": MENTAL_PRIVACY,
                 "auto_send": AUTO_SEND, "auto_deploy": AUTO_DEPLOY}
        entry["hash"] = hashlib.sha256(
            json.dumps(entry, sort_keys=True).encode()).hexdigest()[:16]
        self.journal.append(entry)
        return entry


if __name__ == "__main__":
    r = benchmark()
    print(json.dumps({k: v for k, v in r.items() if k != "rows"}, indent=2))
