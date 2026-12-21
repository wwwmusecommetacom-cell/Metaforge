#!/usr/bin/env python3
"""
Integrated-information proxy for MetaForge (IIT-inspired).

Doug (2026-12-20): "IIT is good too."

Integrated Information Theory (Tononi and colleagues) proposes that
consciousness is identical to integrated information: irreducible
cause-effect power a system has over itself, quantified as Phi.
Exact Phi is computationally intractable beyond tiny systems and its
definition remains contested, so this module computes an honest
PROXY, labelled as such everywhere:

  phi_proxy = mutual information across the weakest bipartition
              (the minimum information partition, in bits)

i.e. how much information the two halves of the system share even
when cut at their weakest seam. Independent modules score ~0.
A purely feedforward chain scores low at its seams. Recurrently
coupled modules -- like our global workspace, where every broadcast
feeds back into every specialist -- score higher.

Differentiation matters too: a system where every module is an
identical copy is integrated but has a tiny repertoire. We therefore
also report repertoire entropy (bits) alongside phi_proxy, following
IIT's balance of integration and differentiation.

This is a measurement tool for architecture comparison. A high
phi_proxy is not evidence of consciousness.

    python3 integration.py
"""
from __future__ import annotations

import itertools, json, math, random
from collections import Counter


def _discretise(series: list[list[float]]) -> list[tuple]:
    """Median-split each module's time series into binary states."""
    columns = list(zip(*series))
    thresholds = []
    for col in columns:
        ordered = sorted(col)
        thresholds.append(ordered[len(ordered) // 2])
    return [tuple(1 if v > thresholds[i] else 0
                  for i, v in enumerate(row)) for row in series]


def _entropy(counter: Counter, total: int) -> float:
    return -sum((c / total) * math.log2(c / total)
                for c in counter.values() if c)


def mutual_information(states: list[tuple], a: tuple, b: tuple) -> float:
    total = len(states)
    joint = Counter((tuple(s[i] for i in a), tuple(s[i] for i in b))
                    for s in states)
    ca = Counter(tuple(s[i] for i in a) for s in states)
    cb = Counter(tuple(s[i] for i in b) for s in states)
    return _entropy(ca, total) + _entropy(cb, total) - _entropy(joint, total)


def phi_proxy(series: list[list[float]]) -> dict:
    """Weakest-bipartition mutual information + repertoire entropy."""
    states = _discretise(series)
    n = len(series[0])
    total = len(states)
    repertoire = _entropy(Counter(states), total)
    weakest, weakest_cut = None, None
    indices = list(range(n))
    for size in range(1, n // 2 + 1):
        for a in itertools.combinations(indices, size):
            b = tuple(i for i in indices if i not in a)
            if size == n - size and a > b:
                continue
            mi = mutual_information(states, a, b)
            if weakest is None or mi < weakest:
                weakest, weakest_cut = mi, (a, b)
    return {
        "phi_proxy_bits": round(weakest, 4),
        "weakest_cut": [list(weakest_cut[0]), list(weakest_cut[1])],
        "repertoire_entropy_bits": round(repertoire, 4),
        "modules": n,
        "samples": total,
        "honesty_note": ("IIT-inspired proxy (weakest-bipartition mutual "
                         "information), not Tononi Phi. Not evidence of "
                         "consciousness."),
    }


# ---- architecture simulations: same modules, different wiring ----
def simulate(architecture: str, steps: int = 4000, modules: int = 5,
             seed: int = 7) -> list[list[float]]:
    rng = random.Random(seed)
    state = [rng.uniform(-1, 1) for _ in range(modules)]
    series = []
    for _ in range(steps):
        noise = [rng.gauss(0, 0.6) for _ in range(modules)]
        if architecture == "independent":
            state = [0.7 * s + e for s, e in zip(state, noise)]
        elif architecture == "feedforward":
            new = [0.7 * state[0] + noise[0]]
            for i in range(1, modules):
                new.append(0.7 * state[i - 1] + 0.3 * state[i] + noise[i])
            state = new
        elif architecture == "recurrent_workspace":
            broadcast = sum(state) / modules  # global workspace broadcast
            state = [0.45 * s + 0.45 * broadcast + e
                     for s, e in zip(state, noise)]
        elif architecture == "identical_copies":
            shared = 0.7 * state[0] + noise[0]
            state = [shared] * modules
        else:
            raise ValueError(architecture)
        series.append(list(state))
    return series


def demo() -> dict:
    results = {}
    for arch in ("independent", "feedforward", "recurrent_workspace",
                 "identical_copies"):
        results[arch] = phi_proxy(simulate(arch))
    return results


def main():
    report = demo()
    print(json.dumps(report, indent=2))
    with open("integration_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print("\nwrote integration_report.json")


if __name__ == "__main__":
    main()
