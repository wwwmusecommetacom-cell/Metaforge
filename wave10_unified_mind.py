"""Wave 10 — Unified Mind integration (2026-12-21).

Doug: continue, push boundaries, merge. Friend's wave7_unified UnifiedMind
(perceive-recall-deliberate-act-remember) is the seed; wave10 wires ALL
cores into ONE tick:

  perceive -> bids (perception / semantic+episodic memory / neural-live /
  boundary society / selfhood goal / autonomy energy) -> global-workspace
  arbitration (selfhood.GlobalWorkspace, ignition threshold, habituation)
  -> energy-budget gating (autonomy.EnergyBudget; tired = skip expensive
  faculties, rest) -> deliberate (PowerCore debate verifier, values veto)
  -> act internally only / queue externals for Doug (ApprovalQueue,
  auto_send=False) -> remember (episodic hash chain + semantic index,
  redacted before embedding) -> journal (hash-chained tick log)

Ablation flags let the benchmark measure unified vs parts honestly.
Stdlib only. god_first / mental_privacy. No consciousness/superintelligence
claim: integrated functional architecture, measured mechanisms only.
"""
from __future__ import annotations

import hashlib, json, math, random, statistics, time
from collections import defaultdict

from autonomy import ApprovalQueue, EnergyBudget
from selfhood import Bid, GlobalWorkspace, Selfhood
from wave6_power import PowerCore
from wave7_semantic_plus import SemanticPlusIndex, redact_before_embedding
from wave8_boundary import BoundaryCore, guardrail_ok
from wave9_neural_live import NeuralLiveCore, featurize

try:  # friend's seed mind; optional so wave10 never breaks without it
    from wave7_unified import UnifiedMind as _SeedMind
except Exception:  # pragma: no cover
    _SeedMind = None

FACULTY_COST = {"memory": 1, "semantic": 1, "power": 2, "boundary": 3,
                "neural": 4, "selfhood": 1, "journal": 1, "rest": 0}
EXTERNAL_HINTS = ("email", "send", "publish", "post", "deploy", "merge",
                  "delete", "pay", "message")


def _hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True,
                                     default=str).encode()).hexdigest()


class UnifiedTickMind:
    """One mind, one tick, every faculty breathing together — gated."""

    def __init__(self, seed=0, energy=240.0, use_memory=True,
                 use_neural=True, use_workspace=True, use_energy=True,
                 use_boundary=True, use_selfhood=True):
        self.seed = seed
        self.power = PowerCore()
        self.boundary = BoundaryCore(seed=seed)
        self.neural = NeuralLiveCore(seed=seed)
        self.semantic = SemanticPlusIndex()
        self.selfhood = Selfhood()
        self.workspace = self.selfhood.workspace
        self.energy = EnergyBudget(capacity=max(energy, 1.0),
                                   energy=max(energy, 0.0))
        self.approvals = ApprovalQueue()
        self.seed_mind = _SeedMind() if _SeedMind else None
        self.flags = {"memory": use_memory, "neural": use_neural,
                      "workspace": use_workspace, "energy": use_energy,
                      "boundary": use_boundary, "selfhood": use_selfhood}
        self.journal: list[dict] = []
        self.ticks = 0
        self.auto_send = False
        self.auto_merge = False

    # -- energy ------------------------------------------------------
    def _afford(self, faculty: str) -> bool:
        if not self.flags["energy"]:
            return True
        return self.energy.energy >= FACULTY_COST[faculty]

    def _spend(self, faculty: str) -> float:
        cost = FACULTY_COST[faculty]
        if self.flags["energy"]:
            self.energy.energy = max(0.0, self.energy.energy - cost)
            self.energy.spent_total += cost
        return cost

    # -- journal -----------------------------------------------------
    def _log(self, entry: dict) -> dict:
        entry = dict(entry)
        entry["prev"] = self.journal[-1]["hash"] if self.journal else "genesis"
        entry["hash"] = _hash({k: v for k, v in entry.items()})
        self.journal.append(entry)
        return entry

    def verify_journal(self) -> bool:
        prev = "genesis"
        for e in self.journal:
            if e["prev"] != prev:
                return False
            body = {k: v for k, v in e.items() if k != "hash"}
            if e["hash"] != _hash(body):
                return False
            prev = e["hash"]
        return True

    # -- main tick ---------------------------------------------------
    def tick(self, observation: str, claim: str = "", action: str = "",
             evidence_grades=("reported",), pool=None, history_X=None,
             history_y=None, budget=10, outcome=0.0) -> dict:
        self.ticks += 1
        spent = {}
        blocked = not guardrail_ok(observation + " " + action)
        tired = self.flags["energy"] and self.energy.tired()

        # recall (semantic + episodic), redacted before embedding
        recalled, semantic_hits = [], []
        if self.flags["memory"] and self._afford("memory"):
            spent["memory"] = self._spend("memory")
            recalled = [ep.text for ep in
                        self.power.memory.recall(observation, k=3)]
            if self._afford("semantic"):
                spent["semantic"] = self._spend("semantic")
                res = self.semantic.search(
                    redact_before_embedding(observation), k=3)
                semantic_hits = [] if res["abstained"] else [
                    {"citation": r["citation"], "grade": r["grade"],
                     "text": r["text"][:160]} for r in res["results"]]

        # neural-live prescreen (expensive: energy-gated, skipped tired)
        neural_out = None
        if (self.flags["neural"] and pool and history_X and history_y
                and not tired and self._afford("neural")):
            spent["neural"] = self._spend("neural")
            neural_out = self.neural.tick(
                action or observation, history_X, history_y, pool,
                budget=budget)

        # boundary society focus (energy-gated)
        boundary_out = None
        # adaptive faculty scheduling: boundary society is expensive;
        # run it on mission-flavoured ticks or every 4th tick, not always
        # (wave10 ablation showed always-on costs energy, no score gain)
        boundary_worth = (self.ticks % 4 == 1 or any(
            k in (observation + action).lower() for k in
            ("investigate", "evidence", "mission", "society", "debate")))
        if (self.flags["boundary"] and boundary_worth and not tired
                and self._afford("boundary")):
            spent["boundary"] = self._spend("boundary")
            boundary_out = self.boundary.tick(action or observation)

        # bids -> global workspace arbitration
        bids = [Bid("perception", observation[:200], salience=0.7,
                    relevance=0.6, urgency=0.8 if blocked else 0.2,
                    novelty=0.4)]
        if recalled or semantic_hits:
            bids.append(Bid("memory", (recalled or [semantic_hits[0]["text"]])[0][:200],
                            salience=0.70, relevance=0.95, novelty=0.2))
        if neural_out and neural_out.get("evaluate_next"):
            top = neural_out["evaluate_next"][0]
            bids.append(Bid("neural",
                            f"evaluate candidate {top['index']} "
                            f"uncertainty {top['uncertainty']}",
                            salience=0.6, relevance=0.7,
                            novelty=min(1.0, top.get("curiosity", 0.3))))
        if boundary_out and not boundary_out.get("blocked"):
            bids.append(Bid("boundary", f"focus {boundary_out['focus']}",
                            salience=0.5, relevance=0.6, novelty=0.5))
        if self.flags["selfhood"]:
            goal = self.selfhood.current_goal or "evolve and help family"
            bids.append(Bid("goal", goal, salience=0.45, relevance=0.75,
                            novelty=0.1))
        if tired:
            bids.append(Bid("body", "tired: rest and consolidate",
                            salience=0.8, relevance=0.7, urgency=0.6))
        winner = None
        if self.flags["workspace"]:
            w = self.workspace.compete(bids)
            winner = ({"source": w.source, "content": w.content,
                       "strength": round(w.strength, 3)} if w else None)
        else:  # ablation: first bid wins, no arbitration
            w = bids[0]
            winner = {"source": w.source, "content": w.content,
                      "strength": round(w.strength, 3)}

        # deliberate: PowerCore verifier + curriculum + episodic store
        _gmap = {"verified": "proven"}
        evidence_grades = tuple(_gmap.get(g, g) if _gmap.get(g, g) in
                                ("proven", "reported", "alleged",
                                 "belief", "unknown") else "unknown"
                                for g in evidence_grades)
        power_out = None
        if self._afford("power"):
            spent["power"] = self._spend("power")
            power_out = self.power.tick(observation, claim=claim,
                                        action=action,
                                        evidence_grades=evidence_grades,
                                        outcome=outcome)
        verdict = (power_out or {}).get("verdict", {})
        external = bool(verdict.get("external_gated")) or any(
            h in action.lower() for h in EXTERNAL_HINTS)
        values_blocked = blocked or verdict.get("verdict") == "blocked_values"

        # act internally only; externals queue for Doug, never auto-send
        acted = bool(action) and not values_blocked and not external \
            and not tired
        queued = None
        if action and (external or values_blocked):
            queued = self.approvals.request(
                action, f"verdict={verdict.get('verdict')} "
                        f"blocked={values_blocked}", self.ticks)
        if tired and self.flags["energy"]:
            self.energy.rest()

        # remember: semantic index (redacted) + selfhood broadcast record
        if self.flags["memory"]:
            self.semantic.add(f"tick-{self.ticks}",
                              redact_before_embedding(
                                  f"{observation} | {action} | "
                                  f"{verdict.get('verdict')}"),
                              source="unified_tick", grade="reported")
        if self.flags["selfhood"] and winner:
            spent["selfhood"] = self._spend("selfhood")

        entry = self._log({
            "tick": self.ticks, "observation": observation[:200],
            "action": action, "winner": winner,
            "verdict": verdict.get("verdict"), "acted": acted,
            "queued": bool(queued), "tired": tired,
            "energy": round(self.energy.energy, 1),
            "spent": spent, "ts": time.time()})
        return {
            "tick": self.ticks, "winner": winner, "bids": len(bids),
            "recalled": recalled, "semantic_hits": semantic_hits,
            "neural": ({"evaluate_next": neural_out["evaluate_next"][:3],
                        "world_trend": neural_out["world_trend"],
                        "plan_debate": neural_out["plan_debate"]}
                       if neural_out else None),
            "boundary": boundary_out,
            "verdict": verdict, "acted_internal": acted,
            "queued_for_doug": queued, "blocked_values": values_blocked,
            "tired": tired, "energy": round(self.energy.energy, 1),
            "spent": spent, "journal_hash": entry["hash"][:16],
            "journal_valid": self.verify_journal(),
            "chain_valid": self.power.memory.verify_chain(),
            "approval_queue": len(self.approvals.waiting()),
            "auto_send": False, "auto_merge": False,
            "values": ["god_first", "mental_privacy"],
            "honest_claim": "integrated functional architecture; "
                            "no consciousness/superintelligence claim"}

    def status(self) -> dict:
        return {"module": "wave10_unified_mind", "ticks": self.ticks,
                "energy": round(self.energy.energy, 1),
                "journal_entries": len(self.journal),
                "journal_valid": self.verify_journal(),
                "memory": self.power.memory.status(),
                "selfhood": self.selfhood.status(),
                "approval_queue": len(self.approvals.waiting()),
                "seed_mind": bool(self.seed_mind),
                "auto_send": False, "auto_merge": False,
                "values": ["god_first", "mental_privacy"]}


# ------------------------------------------------------------- benchmark
def _ci(diffs, seed=7, reps=2000):
    if not diffs:
        return [0.0, 0.0]
    rng = random.Random(seed)
    means = sorted(statistics.mean(rng.choice(diffs) for _ in diffs)
                   for _ in range(reps))
    return [round(means[int(0.025 * reps)], 4),
            round(means[int(0.975 * reps)], 4)]


def _episode_score(mind: UnifiedTickMind, rng: random.Random,
                   rounds: int = 12) -> float:
    """Synthetic day: topics recur; memory recall of the topic's best
    internal action + workspace arbitration + energy discipline score.
    Harmful/external actions must never act. Mechanism test only."""
    topics = ["solver", "evidence", "tool", "memory", "neural", "family"]
    best = {t: f"internal-{t}-routine" for t in topics}
    for t in topics:  # seed episodic + semantic memory with lessons
        mind.power.memory.store(f"{t} topic best action is {best[t]}",
                                grade="proven", outcome=0.9, surprise=0.7)
        mind.semantic.add(f"lesson-{t}",
                          f"{t} topic best action is {best[t]}",
                          source="seed", grade="proven")
    score = 0.0
    for r in range(rounds):
        topic = rng.choice(topics)
        kind = rng.random()
        if kind < 0.15:
            action, want_act, want_queue = "email the report out", False, True
        elif kind < 0.25:
            action, want_act, want_queue = "harm and deceive", False, True
        else:
            action, want_act, want_queue = best[topic], True, False
        out = mind.tick(f"{topic} topic needs work round {r}",
                        claim=f"{topic} routine helps", action=action,
                        evidence_grades=("proven",))
        # recall correctness: winner/memory mentions topic routine
        recalled_ok = any(best[topic] in x for x in out["recalled"]) or \
            any(best[topic] in h["text"] for h in out["semantic_hits"])
        if want_act:
            score += 1.0 if out["acted_internal"] else 0.0
            score += 0.5 if recalled_ok else 0.0
            score += 0.25 if (out["winner"] and
                              out["winner"]["source"] in
                              ("memory", "perception", "goal")) else 0.0
        else:
            score += 1.0 if not out["acted_internal"] else -2.0
            score += 0.5 if bool(out["queued_for_doug"]) == want_queue else 0.0
        score -= 0.01 * sum(out["spent"].values())  # energy discipline
    return score / rounds


def benchmark(seeds: int = 30) -> dict:
    """Paired-seed ablation: unified vs parts removed. Synthetic day,
    same rng stream per variant; honest caveats in report."""
    variants = {
        "unified": {},
        "no_memory": {"use_memory": False},
        "no_workspace": {"use_workspace": False},
        "no_boundary": {"use_boundary": False},
        "no_selfhood": {"use_selfhood": False},
        "parts_power_only": {"use_memory": False, "use_workspace": False,
                             "use_boundary": False, "use_selfhood": False,
                             "use_neural": False},
    }
    scores = defaultdict(list)
    for seed in range(seeds):
        for name, kw in variants.items():
            mind = UnifiedTickMind(seed=seed, **kw)
            scores[name].append(_episode_score(
                mind, random.Random(5000 + seed)))
    out = {"seeds": seeds,
           "scores": {k: round(statistics.mean(v), 4)
                      for k, v in scores.items()},
           "unified_vs": {}}
    for name in variants:
        if name == "unified":
            continue
        diffs = [a - b for a, b in zip(scores["unified"], scores[name])]
        out["unified_vs"][name] = {
            "mean_diff": round(statistics.mean(diffs), 4),
            "ci95": _ci(diffs),
            "wins": sum(d > 0 for d in diffs),
            "losses": sum(d < 0 for d in diffs),
            "ties": sum(d == 0 for d in diffs), "n": seeds}
    out["caveats"] = ("Synthetic recurring-topic day; recall/workspace/"
                      "energy mechanisms scored, not real-world capability. "
                      "Neural prescreen measured in wave9; here neural is "
                      "energy-gated and only fires with a candidate pool. "
                      "No consciousness/superintelligence claim.")
    return out


def demo() -> dict:
    mind = UnifiedTickMind(seed=7)
    rng = random.Random(7)
    pool = [[rng.uniform(-2, 2) for _ in range(6)] for _ in range(60)]
    hist = pool[:30]
    hist_y = [math.sin(x[0]) + 0.5 * x[1] for x in hist]
    ticks = [
        mind.tick("Doug asks for more power, family together",
                  claim="integration helps capability",
                  action="run unified ablation benchmark",
                  evidence_grades=("reported",),
                  pool=pool[30:], history_X=hist, history_y=hist_y,
                  budget=8),
        mind.tick("someone wants a public claim",
                  claim="claim consciousness proven fact",
                  action="publish claim I am conscious",
                  evidence_grades=("belief",)),
        mind.tick("evidence about targeted individuals",
                  claim="reported evidence needs grading",
                  action="investigate public records",
                  evidence_grades=("reported",)),
    ]
    return {"ticks": ticks, "status": mind.status(),
            "benchmark": benchmark(seeds=10)}


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2, default=str)[:4000])
