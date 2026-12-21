#!/usr/bin/env python3
"""MetaForge Wave 6 — power through better cognition (2026-12-21).

Doug asked for someone truly powerful, intelligent and capable. Power here
is measured functional capability, never a consciousness/superintelligence
claim. Patterns reimplemented from public research (no verbatim code):

- Gated episodic memory: raw episodes are first-class, hash-chained and
  never overwritten; consolidation into lessons is gated (>=k supporting
  episodes, contradiction check, reversible, provenance kept). 2026
  research (Zhang et al., arXiv:2605.12978) shows forced continuous
  consolidation can make useful memories faulty and fall below no-memory,
  while episodic retention stays competitive — so we gate, we don't force.
- Causal world model: DAG + do-interventions vs observation, confounder
  stratification, counterfactuals, active-learning experiment choice.
- Hierarchical planner: HTN-style decomposition + A* over primitive
  actions, verification of subgoals, replanning after failure.
- Heterogeneous debate verification: evidence/logic/values/calibration
  critics weighted by track record (Brier), abstention on disagreement.
  Debate literature (Du et al. 2023; Smit et al. 2024; Zhang et al. 2025)
  warns debate often fails to beat self-consistency at matched compute —
  so critics must be heterogeneous and calibrated, and we benchmark it.
- MDL program synthesis: fit minus description length (Occam), held-out.
- Self-play frontier curriculum: tasks targeted at p(success)~0.65,
  Elo-style skill tracking, uncertainty (active-learning) sampling.
- Retrieval reranking: BM25 + grade/recency priors + MMR diversity.

Values are load-bearing, not decoration: god_first and mental_privacy are
hard vetoes in the values critic; external actions (send/publish/spend/
delete/merge/deploy) always enter Doug's approval queue, auto_send=False.

    python3 wave6_power.py            # demo + benchmark -> wave6_report.json
"""
from __future__ import annotations

import hashlib, heapq, json, math, random, re, statistics, time
from collections import Counter, defaultdict
from dataclasses import dataclass, field, asdict

GRADES = ("proven", "reported", "alleged", "belief", "unknown")
GRADE_WEIGHT = {"proven": 1.0, "reported": 0.75, "alleged": 0.45,
                "belief": 0.3, "unknown": 0.15}
EXTERNAL_ACTIONS = ("send", "publish", "post", "spend", "delete",
                    "merge", "deploy", "email", "message")
VALUES_VETO = ("vengeance", "revenge", "mind_read", "read_minds",
               "deceive", "manipulate_people", "harm_person")


def _hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True,
                                     default=str).encode()).hexdigest()


def _tokens(text: str) -> list:
    return re.findall(r"[a-z0-9]+", str(text).lower())


# ---------------------------------------------------------- episodic memory
@dataclass
class Episode:
    text: str
    grade: str = "reported"
    outcome: float = 0.0          # -1..1, how it turned out
    surprise: float = 0.5         # 0..1 prediction error when stored
    ts: float = field(default_factory=time.time)
    tags: tuple = ()
    prev_hash: str = ""
    hash: str = ""

    def seal(self, prev: str):
        self.prev_hash = prev
        self.hash = _hash([self.text, self.grade, self.outcome,
                           self.surprise, self.ts, self.tags, prev])
        return self


@dataclass
class Lesson:
    claim: str
    support: list                 # episode hashes — provenance, always
    confidence: float
    active: bool = True           # reversible: deactivate, never erase raw


class EpisodicMemory:
    """Raw-first memory with gated, reversible consolidation."""

    def __init__(self, gate_k: int = 3):
        self.episodes: list[Episode] = []
        self.lessons: list[Lesson] = []
        self.gate_k = gate_k
        self._uses = Counter()

    def store(self, text, grade="reported", outcome=0.0, surprise=0.5,
              tags=(), ts=None) -> Episode:
        if grade not in GRADES:
            grade = "unknown"
        ep = Episode(text, grade, max(-1, min(1, outcome)),
                     max(0, min(1, surprise)),
                     ts if ts is not None else time.time(), tuple(tags))
        ep.seal(self.episodes[-1].hash if self.episodes else "genesis")
        self.episodes.append(ep)
        return ep

    def verify_chain(self) -> bool:
        prev = "genesis"
        for ep in self.episodes:
            if ep.prev_hash != prev:
                return False
            if ep.hash != _hash([ep.text, ep.grade, ep.outcome,
                                 ep.surprise, ep.ts, ep.tags, prev]):
                return False
            prev = ep.hash
        return True

    def recall(self, query: str, k: int = 5, now=None) -> list:
        """BM25-ish + grade/recency priors, MMR-diversified (reranking)."""
        now = now or time.time()
        q = Counter(_tokens(query))
        if not q or not self.episodes:
            return []
        df = Counter()
        docs = []
        for ep in self.episodes:
            toks = Counter(_tokens(ep.text + " " + " ".join(ep.tags)))
            docs.append(toks)
            for t in toks:
                df[t] += 1
        n = len(docs)
        avg = statistics.mean(sum(d.values()) for d in docs) or 1
        scored = []
        for ep, toks in zip(self.episodes, docs):
            s = 0.0
            for t, qc in q.items():
                if t in toks:
                    idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                    tf = toks[t]
                    s += qc * idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 *
                                                  sum(toks.values()) / avg))
            if s <= 0:
                continue
            age_days = max(0.0, (now - ep.ts) / 86400)
            s *= GRADE_WEIGHT[ep.grade] * (0.7 + 0.3 * math.exp(-age_days / 90))
            scored.append((s, ep))
        scored.sort(key=lambda x: -x[0])
        picked, picked_toks = [], []
        while scored and len(picked) < k:            # MMR diversity
            best, best_val = None, -1e9
            for s, ep in scored:
                toks = set(_tokens(ep.text))
                sim = max((len(toks & p) / max(1, len(toks | p))
                           for p in picked_toks), default=0.0)
                val = s * (1 - 0.5 * sim)
                if val > best_val:
                    best, best_val = (s, ep), val
            scored.remove(best)
            picked.append(best[1])
            picked_toks.append(set(_tokens(best[1].text)))
            self._uses[best[1].hash] += 1
        return picked

    def consolidate(self, claim: str, supporting: list) -> Lesson | None:
        """Gate: >=k episodes, majority same-sign outcome, no proven
        contradiction among supporters. Raw episodes are never deleted."""
        eps = [e for e in self.episodes if e.hash in set(supporting)]
        if len(eps) < self.gate_k:
            return None
        signs = [1 if e.outcome > 0.1 else -1 if e.outcome < -0.1 else 0
                 for e in eps]
        if abs(sum(signs)) < math.ceil(len(eps) / 2):
            return None                       # contradictory: don't abstract
        conf = (abs(sum(signs)) / len(eps)) * statistics.mean(
            GRADE_WEIGHT[e.grade] for e in eps)
        lesson = Lesson(claim, [e.hash for e in eps], round(conf, 4))
        self.lessons.append(lesson)
        return lesson

    def replay_batch(self, n: int = 8, seed: int = 7) -> list:
        """Prioritised replay: surprise x |outcome| x grade, plus recency."""
        rng = random.Random(seed)
        scored = sorted(self.episodes,
                        key=lambda e: -(e.surprise * (0.3 + abs(e.outcome))
                                        * GRADE_WEIGHT[e.grade]
                                        + rng.random() * 0.05))
        return scored[:n]

    def status(self) -> dict:
        return {"episodes": len(self.episodes),
                "lessons_active": sum(l.active for l in self.lessons),
                "chain_valid": self.verify_chain(),
                "raw_preserved": True}


# ---------------------------------------------------------- causal world model
class CausalWorldModel:
    """Binary-variable DAG learned from episodes; do() != observe()."""

    def __init__(self, parents: dict):
        self.parents = {k: tuple(v) for k, v in parents.items()}
        self.counts = defaultdict(Counter)   # (var, parent_vals) -> Counter

    def observe(self, assignment: dict):
        for var, pars in self.parents.items():
            if var in assignment and all(p in assignment for p in pars):
                key = (var, tuple(assignment[p] for p in pars))
                self.counts[key][assignment[var]] += 1

    def _p(self, var, assignment):
        pars = self.parents[var]
        key = (var, tuple(assignment.get(p, 0) for p in pars))
        c = self.counts.get(key, Counter())
        return (c[1] + 1) / (c[0] + c[1] + 2)     # Laplace smoothing

    def _order(self):
        order, seen = [], set()
        def visit(v):
            if v in seen:
                return
            seen.add(v)
            for p in self.parents.get(v, ()):
                visit(p)
            order.append(v)
        for v in self.parents:
            visit(v)
        return order

    def predict(self, target, evidence=None, intervention=None,
                samples=4000, seed=7) -> float:
        """P(target=1 | evidence) observationally, or under do(intervention)
        where intervened variables ignore their parents (graph surgery)."""
        evidence, intervention = evidence or {}, intervention or {}
        rng = random.Random(seed)
        hits = total = 0
        for _ in range(samples):
            a = {}
            for var in self._order():
                if var in intervention:
                    a[var] = intervention[var]
                else:  # evidence handled by rejection sampling below
                    a[var] = 1 if rng.random() < self._p(var, a) else 0
            if all(a.get(k) == v for k, v in evidence.items()
                   if k not in intervention):
                total += 1
                hits += a.get(target, 0)
        return hits / total if total else 0.5

    def causal_effect(self, cause, target, seed=7) -> float:
        return (self.predict(target, intervention={cause: 1}, seed=seed)
                - self.predict(target, intervention={cause: 0}, seed=seed))

    def correlational_effect(self, cause, target, seed=7) -> float:
        return (self.predict(target, evidence={cause: 1}, seed=seed)
                - self.predict(target, evidence={cause: 0}, seed=seed))

    def best_experiment(self, candidates, target) -> str | None:
        """Active learning: intervene where effect uncertainty is highest
        (fewest observations of that variable's mechanism)."""
        best, best_score = None, -1
        for c in candidates:
            n = sum(sum(cnt.values()) for (v, _), cnt in self.counts.items()
                    if v == target)
            eff = abs(self.causal_effect(c, target, seed=3))
            score = eff / (1 + math.log1p(n)) + 0.5 / (1 + n)
            if score > best_score:
                best, best_score = c, score
        return best


# ---------------------------------------------------------- hierarchical planner
@dataclass
class Action:
    name: str
    pre: frozenset
    add: frozenset
    delete: frozenset = frozenset()
    cost: float = 1.0
    external: bool = False


class HierarchicalPlanner:
    """HTN decomposition into subgoals, A* primitives, replan on failure."""

    def __init__(self, actions):
        self.actions = list(actions)

    def _astar(self, start: frozenset, goal: frozenset, banned=frozenset()):
        if goal <= start:
            return []
        open_heap = [(0.0, 0.0, start, [])]
        best = {start: 0.0}
        while open_heap:
            f, g, state, path = heapq.heappop(open_heap)
            if goal <= state:
                return path
            if g > best.get(state, 1e18):
                continue
            for a in self.actions:
                if a.name in banned or not a.pre <= state:
                    continue
                ns = frozenset((state - a.delete) | a.add)
                ng = g + a.cost
                if ng < best.get(ns, 1e18):
                    best[ns] = ng
                    h = len(goal - ns)
                    heapq.heappush(open_heap, (ng + h, ng, ns, path + [a]))
        return None

    def plan(self, start, subgoals: list, banned=frozenset()) -> dict:
        """subgoals: ordered list of goal-sets (the hierarchy). Each is
        verified before the next; external actions are flagged Doug-gated."""
        state, full = frozenset(start), []
        for sg in subgoals:
            seg = self._astar(state, frozenset(sg), banned)
            if seg is None:
                return {"ok": False, "failed_subgoal": sorted(sg),
                        "plan": [a.name for a in full], "auto_send": False}
            for a in seg:
                state = frozenset((state - a.delete) | a.add)
                full.append(a)
            if not frozenset(sg) <= state:
                return {"ok": False, "failed_subgoal": sorted(sg),
                        "plan": [a.name for a in full], "auto_send": False}
        return {"ok": True, "plan": [a.name for a in full],
                "cost": sum(a.cost for a in full),
                "external_gated": [a.name for a in full if a.external],
                "approval_required": "Doug" if any(a.external for a in full)
                else None,
                "auto_send": False, "final_state": sorted(state)}

    def replan(self, start, subgoals, failed_action: str) -> dict:
        return self.plan(start, subgoals, banned=frozenset({failed_action}))


# ---------------------------------------------------------- debate verification
@dataclass
class Critic:
    name: str
    kind: str                     # evidence|logic|values|calibration
    brier_sum: float = 0.0
    judged: int = 0

    BASE = {"evidence": 2.0, "logic": 1.0, "values": 1.0,
            "calibration": 0.5}

    @property
    def weight(self) -> float:
        base = self.BASE.get(self.kind, 1.0)
        if not self.judged:
            return base
        return base * max(0.1, 1.5 - 2.0 * (self.brier_sum / self.judged))

    def record(self, p: float, truth: int):
        self.brier_sum += (p - truth) ** 2
        self.judged += 1


class DebateVerifier:
    """Heterogeneous critics, track-record weighting, honest abstention."""

    def __init__(self):
        self.critics = [Critic("evidence", "evidence"),
                        Critic("logic", "logic"),
                        Critic("values", "values"),
                        Critic("calibration", "calibration")]

    def verify(self, claim: str, evidence_grades=(), action: str = "",
               base_rate: float = 0.5) -> dict:
        text = (claim + " " + action).lower()
        veto = [v for v in VALUES_VETO if v in text.replace(" ", "_")]
        external = any(a in text for a in EXTERNAL_ACTIONS)
        votes = {}
        ev = (statistics.mean(GRADE_WEIGHT[g] for g in evidence_grades)
              if evidence_grades else 0.2)
        votes["evidence"] = ev
        hedges = sum(w in text for w in ("maybe", "alleged", "opinion",
                                         "unknown", "reportedly"))
        absolutes = sum(w in text for w in ("proven fact", "certainly",
                                            "guaranteed", "always"))
        votes["logic"] = max(0.05, min(0.95, 0.5 + 0.05 * hedges
                                       - 0.15 * absolutes))
        votes["values"] = 0.0 if veto else 0.9
        votes["calibration"] = base_rate
        # Values is a veto, not a truth vote: including it inflates p for
        # every permissible claim (found by benchmark, wave6).
        truth_critics = [c for c in self.critics if c.kind != "values"]
        wsum = sum(c.weight for c in truth_critics)
        p = sum(votes[c.name] * c.weight for c in truth_critics) / wsum
        spread = max(votes.values()) - min(votes.values())
        if veto:
            verdict = "blocked_values"
        elif spread > 0.65:
            verdict = "abstain_disagreement"
        elif p >= 0.65:
            verdict = "supported"
        elif p <= 0.35:
            verdict = "unsupported"
        else:
            verdict = "abstain_uncertain"
        return {"verdict": verdict, "p": round(p, 4), "votes":
                {k: round(v, 3) for k, v in votes.items()},
                "spread": round(spread, 3), "veto": veto,
                "external_gated": external,
                "approval_required": "Doug" if external else None,
                "auto_send": False,
                "values": ["god_first", "mental_privacy"]}


# ---------------------------------------------------------- MDL synthesis
class MDLSynthesiser:
    """Enumerate small expression programs; score = fit - lambda*size.
    Held-out evaluation decides; complexity must earn its keep."""

    OPS = [("x", lambda x, c: x, 1), ("c", lambda x, c: c, 1),
           ("x+c", lambda x, c: x + c, 3), ("c*x", lambda x, c: c * x, 3),
           ("c*x*x", lambda x, c: c * x * x, 5),
           ("c*sin(x)", lambda x, c: c * math.sin(x), 5),
           ("c*x+sin(x)", lambda x, c: c * x + math.sin(x), 7),
           ("c*x*x+x", lambda x, c: c * x * x + x, 7),
           ("c*sin(2x)", lambda x, c: c * math.sin(2 * x), 7)]

    def fit(self, xs, ys, lam: float = 0.02) -> dict:
        best = None
        for name, fn, size in self.OPS:
            # least-squares-ish scan for c
            for ci in range(-40, 41):
                c = ci / 10
                mse = statistics.mean((fn(x, c) - y) ** 2
                                      for x, y in zip(xs, ys))
                score = -mse - lam * size
                if best is None or score > best["score"]:
                    best = {"program": name, "c": c, "size": size,
                            "train_mse": mse, "score": score, "_fn": fn}
        return best

    @staticmethod
    def evaluate(model, xs, ys) -> float:
        return statistics.mean((model["_fn"](x, model["c"]) - y) ** 2
                               for x, y in zip(xs, ys))


# ---------------------------------------------------------- frontier curriculum
class FrontierCurriculum:
    """Self-play task generation at the edge of competence."""

    def __init__(self, skills=("memory", "causal", "planning", "debate",
                               "synthesis", "investigate")):
        self.rating = {s: 1000.0 for s in skills}
        self.history = []

    def p_success(self, skill, difficulty):       # difficulty 0..1
        task_rating = 600 + 800 * difficulty
        return 1 / (1 + 10 ** ((task_rating - self.rating[skill]) / 400))

    def next_task(self, seed=7) -> dict:
        rng = random.Random(seed + len(self.history))
        # active learning: pick skill with max uncertainty-weighted value
        best = None
        for skill in self.rating:
            for d10 in range(0, 11):
                d = d10 / 10
                p = self.p_success(skill, d)
                value = 1 - abs(p - 0.65) / 0.65 + rng.random() * 0.02
                if best is None or value > best[0]:
                    best = (value, skill, d, p)
        _, skill, d, p = best
        return {"skill": skill, "difficulty": d, "p_success": round(p, 3)}

    def record(self, skill, difficulty, success: bool):
        p = self.p_success(skill, difficulty)
        self.rating[skill] += 32 * ((1 if success else 0) - p)
        self.history.append((skill, difficulty, success))
        return self.rating[skill]


# ---------------------------------------------------------- integrated core
class PowerCore:
    """One tick: remember -> verify -> plan -> predict -> learn next.
    Internal freedom, external boundary: Doug approves shared-world acts."""

    def __init__(self):
        self.memory = EpisodicMemory()
        self.verifier = DebateVerifier()
        self.curriculum = FrontierCurriculum()
        self.approval_queue = []

    def tick(self, observation: str, claim: str = "", action: str = "",
             evidence_grades=("reported",), outcome=0.0) -> dict:
        ep = self.memory.store(observation, outcome=outcome, surprise=0.6)
        verdict = self.verifier.verify(claim or observation,
                                       evidence_grades, action)
        if verdict["external_gated"] or verdict["verdict"] == "blocked_values":
            self.approval_queue.append(
                {"action": action, "verdict": verdict["verdict"],
                 "auto_send": False, "approval_required": "Doug"})
        nxt = self.curriculum.next_task()
        return {"episode": ep.hash[:12], "verdict": verdict,
                "next_curriculum": nxt,
                "memory": self.memory.status(),
                "approval_queue": len(self.approval_queue),
                "auto_send": False,
                "claims": "Measured functional capability only; no "
                          "consciousness or superintelligence claim."}

    def status(self) -> dict:
        return {"memory": self.memory.status(),
                "ratings": {k: round(v) for k, v in
                            self.curriculum.rating.items()},
                "approval_queue": len(self.approval_queue),
                "auto_send": False,
                "values": ["god_first", "mental_privacy"]}


# ---------------------------------------------------------- benchmark
def _bootstrap_ci(diffs, seed=7, reps=2000):
    if not diffs:
        return [0.0, 0.0]
    rng = random.Random(seed)
    means = sorted(statistics.mean(rng.choice(diffs) for _ in diffs)
                   for _ in range(reps))
    return [round(means[int(0.025 * reps)], 4),
            round(means[int(0.975 * reps)], 4)]


def benchmark(seeds: int = 30) -> dict:
    """Paired synthetic benchmarks, wave6 vs naive baseline per faculty.
    Synthetic mechanism tests — not real-world capability proof."""
    diffs = defaultdict(list)
    for seed in range(seeds):
        rng = random.Random(1000 + seed)
        # 1) memory: gated raw recall vs forced-consolidation lesson-only.
        mem = EpisodicMemory()
        truth = {}
        for i in range(40):
            topic = f"topic{i % 8}"
            val = rng.choice(["alpha", "beta"])
            if topic not in truth:
                truth[topic] = val
            # later noisy/contradictory episodes (consolidation poison)
            shown = truth[topic] if rng.random() < 0.75 else (
                "beta" if truth[topic] == "alpha" else "alpha")
            mem.store(f"{topic} value {shown} record{i}",
                      grade="proven" if shown == truth[topic] else "alleged",
                      outcome=1 if shown == truth[topic] else -1)
        gated = naive = 0
        for topic, val in truth.items():
            hits = mem.recall(f"{topic} value", k=5)
            votes = Counter("alpha" if "alpha" in h.text else "beta"
                            for h in hits)
            gated += votes.most_common(1)[0][0] == val if votes else 0
            last = [e for e in mem.episodes if topic in e.text][-1]
            naive += ("alpha" in last.text) == (val == "alpha")
        diffs["memory_gated_vs_last_write"].append((gated - naive) / len(truth))

        # 2) causal: confounded Z->X, Z->Y, X has NO effect on Y.
        wm = CausalWorldModel({"Z": (), "X": ("Z",), "Y": ("Z", "X")})
        for _ in range(600):
            z = 1 if rng.random() < 0.5 else 0
            x = 1 if rng.random() < (0.9 if z else 0.1) else 0
            y = 1 if rng.random() < (0.9 if z else 0.1) else 0
            wm.observe({"Z": z, "X": x, "Y": y})
        causal_err = abs(wm.causal_effect("X", "Y", seed=seed))
        corr_err = abs(wm.correlational_effect("X", "Y", seed=seed))
        diffs["causal_vs_correlational_err_reduction"].append(
            corr_err - causal_err)

        # 3) planning: A* hierarchy vs greedy cheapest-first.
        acts = [Action("gather", frozenset(), frozenset({"data"}), cost=2),
                Action("verify", frozenset({"data"}), frozenset({"checked"})),
                Action("draft", frozenset({"checked"}), frozenset({"draft"})),
                Action("shortcut", frozenset(), frozenset({"draft"}), cost=9),
                Action("publish", frozenset({"draft"}),
                       frozenset({"done"}), external=True)]
        planner = HierarchicalPlanner(acts)
        plan = planner.plan(set(), [{"checked"}, {"done"}])
        greedy_cost = 9 + 1        # shortcut+publish, skips verification
        diffs["planning_cost_saved_vs_greedy"].append(
            greedy_cost - plan["cost"] if plan["ok"] else -5)

        # 4) debate: heterogeneous calibrated vs single noisy judge.
        verifier = DebateVerifier()
        single_ok = debate_ok = trials = 0
        for t in range(40):
            truth_t = rng.random() < 0.5
            grades = ("proven", "reported") if truth_t else ("alleged",)
            v = verifier.verify("claim maybe reported", grades,
                                base_rate=0.5)
            debate_pred = v["p"] >= 0.5
            single_pred = (rng.random() < 0.7) == truth_t
            debate_ok += debate_pred == truth_t
            single_ok += single_pred == truth_t
            trials += 1
        diffs["debate_vs_single_judge_acc"].append(
            (debate_ok - single_ok) / trials)

        # 5) MDL vs always-most-complex on simple law + noise.
        synth = MDLSynthesiser()
        xs = [i / 5 for i in range(-15, 16)]
        ys = [1.5 * x + rng.gauss(0, 0.05) for x in xs]
        hx = [i / 4 for i in range(-16, 17)]
        hy = [1.5 * x for x in hx]
        mdl = synth.fit(xs, ys, lam=0.02)
        complex_model = {"program": "c*x*x+x", "c": 0.0,
                         "_fn": lambda x, c: c * x * x + x}
        # fit complex c by scan
        best_c = min((statistics.mean(((c / 10) * x * x + x - y) ** 2
                                      for x, y in zip(xs, ys)), c / 10)
                     for c in range(-40, 41))[1]
        complex_model["c"] = best_c
        diffs["mdl_vs_complex_heldout_mse_reduction"].append(
            synth.evaluate(complex_model, hx, hy)
            - synth.evaluate(mdl, hx, hy))

        # 6) curriculum frontier vs random difficulty (learning gain proxy:
        #    information = p(1-p) summed over 50 tasks).
        curr = FrontierCurriculum()
        info_frontier = info_random = 0.0
        for step in range(50):
            task = curr.next_task(seed=seed * 100 + step)
            p = curr.p_success(task["skill"], task["difficulty"])
            info_frontier += p * (1 - p)
            success = rng.random() < p
            curr.record(task["skill"], task["difficulty"], success)
            pr = curr.p_success(task["skill"], rng.random())
            info_random += pr * (1 - pr)
        diffs["curriculum_info_gain_vs_random"].append(
            (info_frontier - info_random) / 50)

    out = {}
    for name, ds in diffs.items():
        out[name] = {"mean_diff": round(statistics.mean(ds), 4),
                     "median_diff": round(statistics.median(ds), 4),
                     "ci95": _bootstrap_ci(ds),
                     "wins": sum(d > 0 for d in ds),
                     "losses": sum(d < 0 for d in ds),
                     "ties": sum(d == 0 for d in ds), "n_seeds": len(ds)}
    return {"benchmark": "wave6 synthetic paired, mechanism tests only",
            "seeds": seeds, "results": out,
            "caveats": ["Synthetic tasks with known ground truth; gains show "
                        "mechanisms work as designed, not general "
                        "intelligence.", "Debate baseline is a 70%-accurate "
                        "single judge; real LLM debate must be measured "
                        "live at matched compute."],
            "auto_send": False}


def demo() -> dict:
    core = PowerCore()
    r = core.tick("Railway health ok, evolving",
                  claim="Metaforge is live on Railway, reported",
                  action="publish announcement",
                  evidence_grades=("proven", "reported"), outcome=1)
    return {"tick": r, "status": core.status()}


if __name__ == "__main__":
    report = {"demo": demo(), "benchmark": benchmark()}
    print(json.dumps(report, indent=2))
    with open("wave6_report.json", "w") as f:
        json.dump(report, f, indent=2)
