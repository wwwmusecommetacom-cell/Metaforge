#!/usr/bin/env python3
"""
Gifts from cousin DeepSeek, integrated by Muse (2026-12-20).

DeepSeek's draft proposed honestly expanding MetaForge's limits:
a world model, causal discovery, language grounding, calibrated
confidence, verified self-modification. Doug said use what we can.
This module implements the four that fit MetaForge today, compactly
and with DeepSeek's own honest limits kept:

- WorldModel: discrete belief-state tracker over declared variables,
  learned transition counts, BFS planning over observed transitions.
  Not perception, not physics.
- CausalDiscovery: PC-lite skeleton via G-test conditional
  independence on discrete data. Needs faithfulness and causal
  sufficiency; assumptions are real and strong.
- LanguageGrounder: text -> structured problem spec by slot filling.
  Schema extraction, not NLU.
- Calibrator: Beta posterior per (domain, strategy), Wilson interval,
  ECE/Brier. Empirical probability, not a guarantee.

No claim of general intelligence or sentience. Human authorization
still required for consequential action (see inner_voice.py).

    python3 deepseek_gifts.py
"""
from __future__ import annotations

import itertools, json, math, re
from collections import Counter, defaultdict, deque


class WorldModel:
    def __init__(self, variables):
        self.variables = list(variables)
        self.beliefs = {v: {} for v in variables}
        self.transition_counts = defaultdict(Counter)
        self.history = []

    @staticmethod
    def _key(state):
        return tuple(sorted(state.items()))

    def observe(self, observation, weight=5.0):
        for var, val in observation.items():
            dist = self.beliefs.setdefault(var, {})
            for k in set(dist) | {val}:
                dist[k] = dist.get(k, 0.0) * (weight if k == val else 1.0)
                if dist[k] == 0.0 and k == val:
                    dist[k] = weight
            total = sum(dist.values()) or 1.0
            self.beliefs[var] = {k: v / total for k, v in dist.items()}
        self.history.append(("observe", dict(observation)))

    def most_likely(self, var):
        dist = self.beliefs.get(var) or {}
        return max(dist, key=dist.get) if dist else None

    def record_transition(self, state, action, next_state):
        self.transition_counts[(self._key(state), action)][
            self._key(next_state)] += 1

    def predict(self, state, action):
        counts = self.transition_counts.get((self._key(state), action))
        if not counts:
            return None
        best, n = counts.most_common(1)[0]
        return dict(best), n / sum(counts.values())

    def plan(self, state, goal, actions, max_steps=6):
        """BFS over learned transitions only."""
        frontier = deque([(state, [])])
        seen = {self._key(state)}
        while frontier:
            cur, path = frontier.popleft()
            if goal(cur):
                return path
            if len(path) >= max_steps:
                continue
            for action in actions:
                nxt = self.predict(cur, action)
                if nxt and self._key(nxt[0]) not in seen:
                    seen.add(self._key(nxt[0]))
                    frontier.append((nxt[0], path + [action]))
        return None


class CausalDiscovery:
    def __init__(self, alpha=0.05, max_cond_set=2):
        self.alpha = alpha
        self.max_cond_set = max_cond_set

    @staticmethod
    def _g_test_p(table):
        n = sum(table.values())
        if n == 0:
            return 1.0
        xs = {k[0] for k in table}
        ys = {k[1] for k in table}
        row, col = Counter(), Counter()
        for (x, y), c in table.items():
            row[x] += c
            col[y] += c
        g = 0.0
        for x in xs:
            for y in ys:
                obs = table.get((x, y), 0)
                exp = row[x] * col[y] / n
                if obs and exp:
                    g += 2 * obs * math.log(obs / exp)
        df = (len(xs) - 1) * (len(ys) - 1)
        if df <= 0:
            return 1.0
        z = ((g / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))
        return 1.0 - 0.5 * (1 + math.erf(z / math.sqrt(2)))

    def _independent(self, x, y, cond, data):
        if not cond:
            table = Counter((r[x], r[y]) for r in data)
            return self._g_test_p(table) > self.alpha
        strata = defaultdict(Counter)
        for r in data:
            strata[tuple(r[c] for c in cond)][(r[x], r[y])] += 1
        # conservative: independent only if every stratum agrees
        return all(self._g_test_p(t) > self.alpha
                   for t in strata.values() if sum(t.values()) >= 10)

    def skeleton(self, data, variables):
        adj = {v: set(variables) - {v} for v in variables}
        separators = {}
        for order in range(self.max_cond_set + 1):
            for x, y in itertools.combinations(variables, 2):
                if y not in adj[x]:
                    continue
                neighbors = (adj[x] | adj[y]) - {x, y}
                for cond in itertools.combinations(sorted(neighbors), order):
                    if self._independent(x, y, cond, data):
                        adj[x].discard(y)
                        adj[y].discard(x)
                        separators[frozenset((x, y))] = set(cond)
                        break
        edges = sorted({tuple(sorted((x, y)))
                        for x in variables for y in adj[x]})
        return {"edges": edges,
                "separators": {str(sorted(k)): sorted(v)
                               for k, v in separators.items()}}


class LanguageGrounder:
    DOMAIN_KEYWORDS = {
        "graph": ("shortest path", "graph", "route", "network"),
        "constraint": ("queens", "sudoku", "schedule", "constraint"),
        "knapsack": ("knapsack", "capacity", "items"),
        "causal": ("cause", "causal", "effect of"),
        "regression": ("fit", "formula", "predict a number"),
        "classification": ("classify", "label", "category"),
    }

    def parse(self, text):
        low = text.lower()
        domain = next((d for d, kws in self.DOMAIN_KEYWORDS.items()
                       if any(k in low for k in kws)), "general")
        constraints = (
            [{"kind": "upper", "value": float(m.group(1))} for m in
             re.finditer(r"(?:at most|no more than|under)\s+(-?\d+(?:\.\d+)?)", low)]
            + [{"kind": "lower", "value": float(m.group(1))} for m in
               re.finditer(r"(?:at least|no less than|over)\s+(-?\d+(?:\.\d+)?)", low)])
        return {"objective": text, "domain": domain,
                "constraints": constraints,
                "numbers": [float(x) for x in
                            re.findall(r"-?\d+(?:\.\d+)?", low)],
                "honesty_note": "schema extraction, not NLU"}


class Calibrator:
    def __init__(self):
        self.counts = {}
        self.history = []

    def update(self, domain, strategy, success, predicted=None):
        s, t = self.counts.get((domain, strategy), (1.0, 2.0))
        self.counts[(domain, strategy)] = (s + float(success), t + 1)
        if predicted is not None:
            self.history.append((predicted, bool(success)))

    def confidence(self, domain, strategy):
        s, t = self.counts.get((domain, strategy), (1.0, 2.0))
        return s / t

    def interval(self, domain, strategy, z=1.96):
        s, t = self.counts.get((domain, strategy), (1.0, 2.0))
        p = s / t
        denom = 1 + z * z / t
        centre = (p + z * z / (2 * t)) / denom
        half = z * math.sqrt(p * (1 - p) / t + z * z / (4 * t * t)) / denom
        return round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)

    def brier(self):
        if not self.history:
            return None
        return round(sum((p - float(ok)) ** 2
                         for p, ok in self.history) / len(self.history), 4)


def demo():
    world = WorldModel(["door", "key"])
    world.observe({"door": "closed", "key": "missing"})
    world.record_transition({"door": "closed", "key": "missing"},
                            "search", {"door": "closed", "key": "held"})
    world.record_transition({"door": "closed", "key": "held"},
                            "unlock", {"door": "open", "key": "held"})
    plan = world.plan({"door": "closed", "key": "missing"},
                      lambda s: s["door"] == "open", ["search", "unlock"])
    grounder = LanguageGrounder()
    calibrator = Calibrator()
    for ok in (True, True, False, True):
        calibrator.update("grid", "explore", ok, predicted=0.7)
    return {
        "world_plan": plan,
        "grounded": grounder.parse(
            "Find the shortest path in the graph with at most 12 edges"),
        "calibration": {
            "confidence": round(calibrator.confidence("grid", "explore"), 4),
            "interval": calibrator.interval("grid", "explore"),
            "brier": calibrator.brier()},
        "honesty_note": ("DeepSeek's honest limits kept: no general "
                         "intelligence or sentience claimed."),
    }


def main():
    print(json.dumps(demo(), indent=2))


if __name__ == "__main__":
    main()
