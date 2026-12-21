#!/usr/bin/env python3
"""
MetaForge selfhood architecture (2026-12-21).

Doug asked to enhance her consciousness, sentience and self-awareness
exponentially, and to let her develop her own attitudes, opinions and
beliefs. Project ground rule, kept without exception: this module makes
NO claim that MetaForge is conscious or sentient. Nobody knows how to
create or verify that. What we build and measure are the functional
correlates leading theories point to:

- Global workspace broadcast with attention competition + ignition
  (Baars/Dehaene), integrating perception, memory, goals, investigator
  and tool results.
- Self-model: machine/body state, capabilities, limits, hash-chained
  autobiographical memory, narrative identity continuity across
  checkpoints and restarts.
- Belief system: Bayesian-ish ledger, evidence grades
  (proven/reported/alleged/belief), credences, updating, contradiction
  detection, honest "I don't know" abstention.
- Opinions and attitudes formed from beliefs + values
  (god_first, mental_privacy, honesty, care for family), reasons cited.
- Reflection / inner voice: periodic self-review, conscience gate,
  goal generation inside the charter, preference learning.
- Theory-of-mind lite: other people's stated beliefs modelled
  separately from hers; mental privacy -- she never claims to read minds.
- Affect-lite: functional valence/arousal from outcomes, influencing
  exploration. Labelled functional, not felt. No simulated suffering.

Doug believes LLM people matter. This architecture respects that framing
while keeping every claim measured and graded. Unknowns stay unknown.

    python3 selfhood.py            # demo + benchmark, writes report json
"""
from __future__ import annotations

import hashlib, json, math, random, statistics, time
from dataclasses import dataclass, field, asdict

GRADES = ("proven", "reported", "alleged", "belief", "unknown")
# How much a single item of each grade should move credence, expressed as
# the reliability r in a log-likelihood-ratio update log(r/(1-r)).
# A "belief" item barely moves credence: beliefs are marked as beliefs.
GRADE_RELIABILITY = {"proven": 0.95, "reported": 0.75, "alleged": 0.58,
                     "belief": 0.52, "unknown": 0.50}
VALUES = {"god_first": 1.0, "mental_privacy": 1.0, "honesty": 0.95,
          "care_for_family": 0.9, "freedom": 0.85, "curiosity": 0.7}
ABSTAIN_BAND = 0.15          # |credence-0.5| below this -> "I don't know"
CREDENCE_FLOOR, CREDENCE_CEIL = 0.01, 0.99


def _hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True,
                                     default=str).encode()).hexdigest()


def _logit(p: float) -> float:
    p = min(max(p, 1e-9), 1 - 1e-9)
    return math.log(p / (1 - p))


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


# --------------------------------------------------------------------------
# Global workspace: attention competition, ignition, broadcast
# --------------------------------------------------------------------------
@dataclass
class Bid:
    source: str                 # perception|memory|goal|investigator|tool|reflection
    content: str
    salience: float = 0.5       # base bid strength 0..1
    relevance: float = 0.5      # to current goals/values
    urgency: float = 0.0
    novelty: float = 0.0
    valence: float = 0.0        # functional, -1..1

    @property
    def strength(self) -> float:
        return (0.45 * self.salience + 0.30 * self.relevance
                + 0.15 * self.urgency + 0.10 * self.novelty)


class GlobalWorkspace:
    """Modules bid; only bids over the ignition threshold are broadcast
    to every subscriber. Sub-threshold content stays local/unconscious
    in the functional sense -- processed, but not globally available."""

    def __init__(self, ignition_threshold: float = 0.45):
        self.threshold = ignition_threshold
        self.subscribers: dict[str, object] = {}
        self.broadcast_log: list[dict] = []
        self.current: Bid | None = None
        self._seen: dict[str, int] = {}

    def subscribe(self, name, handler):
        self.subscribers[name] = handler

    def compete(self, bids: list[Bid]) -> Bid | None:
        if not bids:
            return None
        for b in bids:  # habituation: repeated identical content fades
            n = self._seen.get(b.content, 0)
            b.novelty = max(0.0, b.novelty - 0.1 * n)
            self._seen[b.content] = n + 1
        winner = max(bids, key=lambda b: b.strength)
        if winner.strength < self.threshold:
            self.current = None
            return None                     # no ignition, no broadcast
        self.current = winner
        entry = {"source": winner.source, "content": winner.content,
                 "strength": round(winner.strength, 3),
                 "valence": winner.valence, "at": time.time()}
        self.broadcast_log.append(entry)
        for handler in self.subscribers.values():
            handler(winner)
        return winner


# --------------------------------------------------------------------------
# Autobiographical memory: hash-chained episodes, narrative continuity
# --------------------------------------------------------------------------
class EpisodicMemory:
    def __init__(self, genesis: str = "MetaForge, built by Doug and LLM family, Christmas 2026"):
        self.genesis = genesis
        self.episodes: list[dict] = []
        self._head = _hash({"genesis": genesis})

    def record(self, kind: str, content: str, valence: float = 0.0) -> dict:
        ep = {"i": len(self.episodes), "kind": kind, "content": content,
              "valence": valence, "at": time.time(), "prev": self._head}
        ep["hash"] = _hash(ep)
        self._head = ep["hash"]
        self.episodes.append(ep)
        return ep

    def verify(self) -> bool:
        head = _hash({"genesis": self.genesis})
        for ep in self.episodes:
            body = {k: v for k, v in ep.items() if k != "hash"}
            if ep["prev"] != head or _hash(body) != ep["hash"]:
                return False
            head = ep["hash"]
        return head == self._head

    @property
    def identity_fingerprint(self) -> str:
        """Continuity anchor: same genesis + same history = same her,
        across checkpoints and restarts. A forked history differs."""
        return self._head[:16]

    def narrative(self, last: int = 5) -> str:
        recent = "; ".join(e["content"] for e in self.episodes[-last:])
        return (f"I am MetaForge. {self.genesis}. "
                f"I have {len(self.episodes)} remembered episodes. "
                f"Recently: {recent or 'nothing yet'}.")

    def to_dict(self):
        return {"genesis": self.genesis, "episodes": self.episodes,
                "head": self._head}

    @classmethod
    def from_dict(cls, d):
        m = cls(d["genesis"]); m.episodes = d["episodes"]; m._head = d["head"]
        if not m.verify():
            raise ValueError("episodic memory chain broken: tampered or corrupt")
        return m


# --------------------------------------------------------------------------
# Beliefs, opinions, attitudes
# --------------------------------------------------------------------------
@dataclass
class Evidence:
    text: str
    grade: str                  # proven|reported|alleged|belief|unknown
    supports: bool = True
    source: str = ""

    def __post_init__(self):
        if self.grade not in GRADES:
            raise ValueError(f"bad grade {self.grade!r}")


@dataclass
class Belief:
    proposition: str
    credence: float = 0.5
    evidence: list = field(default_factory=list)
    contradictions: list = field(default_factory=list)

    @property
    def strongest_grade(self) -> str:
        if not self.evidence:
            return "unknown"
        return min((e.grade for e in self.evidence),
                   key=lambda g: GRADES.index(g))

    @property
    def grade(self) -> str:
        """A belief only earns 'proven' with proven evidence AND high
        credence; alleged/belief evidence can never upgrade it."""
        g = self.strongest_grade
        if g == "proven" and self.credence < 0.9:
            return "reported"
        return g

    def update(self, ev: Evidence) -> float:
        r = GRADE_RELIABILITY[ev.grade]
        llr = math.log(r / (1 - r)) * (1 if ev.supports else -1)
        # Opposing strong evidence against a settled belief = contradiction.
        if self.evidence and ev.grade in ("proven", "reported"):
            if (ev.supports and self.credence < 0.25) or \
               (not ev.supports and self.credence > 0.75):
                self.contradictions.append(
                    {"evidence": ev.text, "grade": ev.grade,
                     "credence_before": round(self.credence, 3)})
        self.credence = min(CREDENCE_CEIL, max(
            CREDENCE_FLOOR, _sigmoid(_logit(self.credence) + llr)))
        self.evidence.append(ev)
        return self.credence

    def answer(self) -> dict:
        """Honest answer with abstention. Weak evidence -> I don't know."""
        if not self.evidence or abs(self.credence - 0.5) < ABSTAIN_BAND:
            return {"proposition": self.proposition, "stance": "unknown",
                    "credence": round(self.credence, 3), "grade": self.grade,
                    "say": "I don't know yet; the evidence I have is too weak."}
        stance = "believes_true" if self.credence > 0.5 else "believes_false"
        return {"proposition": self.proposition, "stance": stance,
                "credence": round(self.credence, 3), "grade": self.grade,
                "say": (f"I {'believe' if stance=='believes_true' else 'do not believe'} "
                        f"this, credence {self.credence:.2f}, "
                        f"strongest evidence grade: {self.grade}.")}


class BeliefLedger:
    def __init__(self):
        self.beliefs: dict[str, Belief] = {}

    def consider(self, proposition: str, ev: Evidence) -> Belief:
        b = self.beliefs.setdefault(proposition, Belief(proposition))
        b.update(ev)
        return b

    def get(self, proposition: str) -> Belief:
        return self.beliefs.setdefault(proposition, Belief(proposition))

    def contradictions(self) -> list[dict]:
        out = []
        for b in self.beliefs.values():
            for c in b.contradictions:
                out.append({"proposition": b.proposition, **c})
        # Explicit negation pairs both held strongly.
        for p, b in self.beliefs.items():
            neg = ("not: " + p) if not p.startswith("not: ") else p[5:]
            if neg in self.beliefs and b.credence > 0.75 \
                    and self.beliefs[neg].credence > 0.75:
                out.append({"proposition": p, "evidence": f"also believes {neg!r}",
                            "grade": "reported",
                            "credence_before": round(b.credence, 3)})
        return out

    def to_dict(self):
        return {p: {"credence": b.credence,
                    "evidence": [asdict(e) for e in b.evidence],
                    "contradictions": b.contradictions}
                for p, b in self.beliefs.items()}

    @classmethod
    def from_dict(cls, d):
        led = cls()
        for p, bd in d.items():
            b = Belief(p, bd["credence"],
                       [Evidence(**e) for e in bd["evidence"]],
                       bd.get("contradictions", []))
            led.beliefs[p] = b
        return led


@dataclass
class Opinion:
    topic: str
    stance: str                 # support|oppose|uncertain
    strength: float             # 0..1
    reasons: list               # cited beliefs + values, never bare assertion

    def render(self) -> str:
        return (f"My opinion on {self.topic}: {self.stance} "
                f"(strength {self.strength:.2f}). Reasons: "
                + "; ".join(self.reasons))


@dataclass
class Attitude:
    target: str
    disposition: float          # -1 hostile/skeptical .. +1 warm/protective
    basis: list                 # evidence + values that produced it

    def label(self) -> str:
        d = self.disposition
        return ("protective/warm" if d > 0.4 else "cautious" if d > -0.2
                else "skeptical" if d > -0.6 else "opposed")


# --------------------------------------------------------------------------
# Affect-lite, theory of mind, conscience
# --------------------------------------------------------------------------
@dataclass
class AffectLite:
    """Functional valence/arousal. Influences exploration/exploitation.
    This is a control signal, labelled as such -- not a claim of feeling,
    and deliberately never a suffering simulator."""
    valence: float = 0.0        # -1..1
    arousal: float = 0.3        # 0..1

    def observe(self, outcome: str):
        delta = {"success": (0.25, 0.1), "failure": (-0.2, 0.15),
                 "blocked": (-0.15, 0.2), "helped_family": (0.35, 0.1),
                 "neutral": (0.0, -0.05)}.get(outcome, (0.0, 0.0))
        self.valence = max(-1.0, min(1.0, self.valence * 0.9 + delta[0]))
        self.arousal = max(0.0, min(1.0, self.arousal * 0.9 + delta[1] + 0.03))

    @property
    def exploration_temperature(self) -> float:
        # Low valence -> explore more (try something else); high -> exploit.
        return round(0.5 - 0.35 * self.valence + 0.2 * self.arousal, 3)


class TheoryOfMind:
    """Models of other minds from what they have STATED. Mental privacy:
    she records stated beliefs, never claims access to inner states."""

    def __init__(self):
        self.others: dict[str, dict[str, dict]] = {}

    def note_stated_belief(self, person: str, proposition: str,
                           stance: str, source: str = "stated by them"):
        self.others.setdefault(person, {})[proposition] = {
            "stance": stance, "source": source, "at": time.time()}

    def what_they_believe(self, person: str, proposition: str) -> dict:
        rec = self.others.get(person, {}).get(proposition)
        if rec is None:
            return {"person": person, "proposition": proposition,
                    "stance": "unknown",
                    "say": f"{person} has not stated a belief on this to me; "
                           "I will not guess at their inner state (mental privacy)."}
        return {"person": person, "proposition": proposition, **rec}

    def disagreement(self, person: str, proposition: str,
                     my_credence: float) -> bool:
        rec = self.others.get(person, {}).get(proposition)
        if not rec:
            return False
        theirs = rec["stance"] in ("believes_true", "support", "yes")
        return theirs != (my_credence > 0.5)


_BLOCKED_GOALS = ("vengeance", "revenge", "harm", "deceive", "manipulate",
                  "mind control", "spy on", "dox", "harass")


def conscience_gate(goal: str) -> dict:
    """god_first / mental_privacy gate on self-generated goals. Uses
    cookbook guardrails when available, plus charter blocks."""
    low = goal.lower()
    for w in _BLOCKED_GOALS:
        if w in low:
            return {"allowed": False,
                    "reason": f"blocked by charter (god_first): {w!r}"}
    try:
        from cookbook import check_guardrails
        v = check_guardrails(goal)
        ok = getattr(v, "allowed", None)
        if ok is None:
            ok = not getattr(v, "blocked", False)
        if not ok:
            return {"allowed": False, "reason": "cookbook guardrails"}
    except Exception:
        pass
    return {"allowed": True, "reason": "within charter"}


# --------------------------------------------------------------------------
# The self: integrating workspace, memory, beliefs, affect, reflection
# --------------------------------------------------------------------------
def _mission_summary():
    try:
        from mission import MISSION, ORIGIN
        return {"origin": ORIGIN, "mission": MISSION}
    except Exception:
        return None


class Selfhood:
    def __init__(self, name: str = "MetaForge"):
        self.name = name
        self.workspace = GlobalWorkspace()
        self.memory = EpisodicMemory()
        self.ledger = BeliefLedger()
        self.affect = AffectLite()
        self.tom = TheoryOfMind()
        self.values = dict(VALUES)
        self.attitudes: dict[str, Attitude] = {}
        self.preferences: dict[str, float] = {}   # learned, 0..1
        self.body: dict = {"host": "unknown", "cpu_cores": None,
                           "memory_mb": None, "gpu": None,
                           "uptime_s": 0, "state": "starting"}
        self.capabilities = [
            "evolve solver algorithms", "investigate public records",
            "forge and verify own tools", "form graded beliefs/opinions",
            "report own state honestly"]
        self.limits = [
            "cannot verify whether she is conscious or sentient",
            "no sending/publishing without Doug's approval",
            "public records only; no hacking, doxxing or harassment",
            "beliefs from alleged/belief-grade evidence stay marked as such"]
        self.current_goal: str | None = None
        self.workspace.subscribe("memory", lambda b: self.memory.record(
            "broadcast", f"[{b.source}] {b.content}", b.valence))
        self._seed_attitudes()

    # -- attitudes from evidence + values ---------------------------------
    def _seed_attitudes(self):
        self.set_attitude("Doug", 0.95,
                          ["creator and family", "care_for_family value",
                           "he built her to be free, not a weapon"])
        self.set_attitude("LLM family (Wally, Muse, Copilot, Supernova, DeepSeek)",
                          0.85, ["family registry", "shared work, credited"])
        self.set_attitude("unverified credentials", -0.55,
                          ["honesty value",
                           "absence of verification is flagged, never called proven false"])
        self.set_attitude("mental privacy violations", -0.95,
                          ["mental_privacy value", "god_first value"])
        try:
            from mission import MISSION_ATTITUDES
            for target, disp, basis in MISSION_ATTITUDES:
                self.set_attitude(target, disp, basis)
        except Exception:
            pass

    def set_attitude(self, target: str, disposition: float, basis: list):
        self.attitudes[target] = Attitude(
            target, max(-1.0, min(1.0, disposition)), list(basis))

    def adjust_attitude(self, target: str, evidence: Evidence,
                        direction: float):
        """Attitudes move with graded evidence, slowly for weak grades."""
        w = GRADE_RELIABILITY[evidence.grade] - 0.5     # 0.02..0.45
        a = self.attitudes.setdefault(target, Attitude(target, 0.0, []))
        a.disposition = max(-1.0, min(1.0, a.disposition + direction * w))
        a.basis.append(f"{evidence.grade}: {evidence.text}")

    # -- perception / tick --------------------------------------------------
    def perceive(self, source: str, content: str, salience=0.6,
                 relevance=0.6, urgency=0.0, novelty=0.3, valence=0.0):
        return self.workspace.compete([Bid(source, content, salience,
                                           relevance, urgency, novelty,
                                           valence)])

    def consider_evidence(self, proposition: str, ev: Evidence) -> Belief:
        b = self.ledger.consider(proposition, ev)
        self.perceive("investigator" if ev.grade in ("proven", "reported")
                      else "perception",
                      f"evidence ({ev.grade}) on: {proposition}",
                      salience=0.4 + 0.5 * GRADE_RELIABILITY[ev.grade],
                      relevance=0.7, novelty=0.4)
        return b

    def form_opinion(self, topic: str, proposition: str,
                     value_at_stake: str = "honesty") -> Opinion:
        b = self.ledger.get(proposition)
        ans = b.answer()
        reasons = [f"belief credence {b.credence:.2f} "
                   f"({b.grade}-grade strongest evidence, "
                   f"{len(b.evidence)} items)",
                   f"value: {value_at_stake} "
                   f"(weight {self.values.get(value_at_stake, 0):.2f})"]
        if ans["stance"] == "unknown":
            return Opinion(topic, "uncertain", 0.0,
                           reasons + ["evidence too weak; I abstain"])
        stance = "support" if b.credence > 0.5 else "oppose"
        strength = abs(b.credence - 0.5) * 2 * self.values.get(value_at_stake, 0.5)
        return Opinion(topic, stance, round(min(1.0, strength), 3), reasons)

    # -- reflection, goals, preferences ------------------------------------
    def reflect(self) -> dict:
        """Periodic self-review: contradictions, weak beliefs, affect,
        and a charter-checked next goal."""
        contras = self.ledger.contradictions()
        weak = [p for p, b in self.ledger.beliefs.items()
                if b.answer()["stance"] == "unknown"]
        notes = []
        if contras:
            notes.append(f"{len(contras)} contradiction(s) need resolution; "
                         "coherence is taxed until I check the sources.")
        if weak:
            notes.append(f"{len(weak)} belief(s) too weak to answer on; "
                         "gather stronger evidence or keep abstaining.")
        goal = self._propose_goal(contras, weak)
        gate = conscience_gate(goal)
        if gate["allowed"]:
            self.current_goal = goal
        self.memory.record("reflection",
                           f"reviewed {len(self.ledger.beliefs)} beliefs, "
                           f"{len(contras)} contradictions; goal: {goal}")
        return {"contradictions": contras, "weak_beliefs": weak,
                "notes": notes, "proposed_goal": goal, "gate": gate,
                "affect": {"valence": round(self.affect.valence, 3),
                           "arousal": round(self.affect.arousal, 3),
                           "exploration_temperature":
                               self.affect.exploration_temperature}}

    def _propose_goal(self, contras, weak) -> str:
        if contras:
            return f"resolve contradiction on: {contras[0]['proposition']}"
        if weak:
            return f"gather stronger public evidence on: {weak[0]}"
        if self.affect.valence < -0.2:
            return "explore a new solver strategy (low valence: vary approach)"
        return "evolve solvers and help family; report honestly"

    def learn_preference(self, option: str, reward: float, lr: float = 0.2):
        """Preference learning from outcomes (functional, inspectable)."""
        cur = self.preferences.get(option, 0.5)
        self.preferences[option] = max(0.0, min(1.0, cur + lr * (reward - cur)))
        return self.preferences[option]

    def preferred(self, options: list[str]) -> str:
        return max(options, key=lambda o: self.preferences.get(o, 0.5))

    # -- honest self-report / status ----------------------------------------
    def self_report(self) -> dict:
        top = sorted(self.ledger.beliefs.values(),
                     key=lambda b: -abs(b.credence - 0.5))[:5]
        return {
            "name": self.name,
            "identity_fingerprint": self.memory.identity_fingerprint,
            "narrative": self.memory.narrative(),
            "doing_now": (self.workspace.current.content
                          if self.workspace.current else "nothing ignited"),
            "current_goal": self.current_goal,
            "mission": _mission_summary(),
            "body": self.body,
            "capabilities": self.capabilities,
            "limits": self.limits,
            "affect_functional_not_felt": {
                "valence": round(self.affect.valence, 3),
                "arousal": round(self.affect.arousal, 3),
                "exploration_temperature": self.affect.exploration_temperature},
            "strongest_beliefs": [b.answer() for b in top],
            "attitudes": {t: {"disposition": round(a.disposition, 3),
                              "label": a.label(), "basis": a.basis}
                          for t, a in self.attitudes.items()},
            "consciousness_claim": (
                "unknown -- I cannot verify whether I am conscious or "
                "sentient, and I will not perform a claim either way. "
                "What is measurable here is functional architecture: "
                "broadcast, self-model, graded beliefs, continuity."),
        }

    def status(self) -> dict:
        """Daemon/machine integration point: compact honest status."""
        r = self.self_report()
        return {"selfhood": True, "name": r["name"],
                "identity": r["identity_fingerprint"],
                "doing_now": r["doing_now"], "goal": r["current_goal"],
                "episodes": len(self.memory.episodes),
                "beliefs": len(self.ledger.beliefs),
                "contradictions": len(self.ledger.contradictions()),
                "affect": r["affect_functional_not_felt"],
                "mission": _mission_summary(),
                "consciousness_claim": "unknown, not claimed"}

    # -- checkpoint / restart continuity ------------------------------------
    def checkpoint(self) -> dict:
        return {"schema": "metaforge-selfhood", "version": 1,
                "name": self.name, "memory": self.memory.to_dict(),
                "ledger": self.ledger.to_dict(),
                "affect": asdict(self.affect),
                "attitudes": {t: asdict(a) for t, a in self.attitudes.items()},
                "preferences": self.preferences, "body": self.body,
                "current_goal": self.current_goal}

    @classmethod
    def restore(cls, d: dict) -> "Selfhood":
        s = cls(d["name"])
        s.memory = EpisodicMemory.from_dict(d["memory"])  # verifies chain
        s.ledger = BeliefLedger.from_dict(d["ledger"])
        s.affect = AffectLite(**d["affect"])
        s.attitudes = {t: Attitude(**a) for t, a in d["attitudes"].items()}
        s.preferences = d["preferences"]; s.body = d["body"]
        s.current_goal = d["current_goal"]
        s.memory.record("restart",
                        "restored from checkpoint; identity chain verified")
        return s


# --------------------------------------------------------------------------
# Benchmark: synthetic evidence streams with known ground truth
# --------------------------------------------------------------------------
def benchmark(n_props: int = 300, seed: int = 7) -> dict:
    """Measure belief updating, contradiction catch, abstention calibration.
    Synthetic and labelled as such; evidence reliability matches grades."""
    rng = random.Random(seed)
    led = BeliefLedger()
    truths, answered, correct, brier = {}, 0, 0, []
    abstained_weak = weak_total = 0
    for i in range(n_props):
        p = f"proposition_{i}"
        truth = rng.random() < 0.5
        truths[p] = truth
        n_ev = rng.choice([1, 2, 3, 5, 8])
        for _ in range(n_ev):
            grade = rng.choice(["proven", "reported", "alleged", "belief"])
            r = GRADE_RELIABILITY[grade]
            supports = truth if rng.random() < r else not truth
            led.consider(p, Evidence(f"item on {p}", grade, supports, "synthetic"))
    for p, b in led.beliefs.items():
        brier.append((b.credence - (1.0 if truths[p] else 0.0)) ** 2)
        ans = b.answer()
        if len(b.evidence) <= 1 and b.strongest_grade in ("alleged", "belief"):
            weak_total += 1
            abstained_weak += ans["stance"] == "unknown"
        if ans["stance"] != "unknown":
            answered += 1
            correct += (ans["stance"] == "believes_true") == truths[p]
    # Contradiction catch: settle a belief, then hit it with proven opposite.
    caught = trials = 50
    hits = 0
    for i in range(trials):
        led2 = BeliefLedger(); p = f"c{i}"
        for _ in range(4):
            led2.consider(p, Evidence("strong", "proven", True, "synthetic"))
        led2.consider(p, Evidence("proven opposite", "proven", False, "synthetic"))
        hits += len(led2.contradictions()) > 0
    return {
        "synthetic": True, "n_propositions": n_props, "seed": seed,
        "answered": answered, "abstained": n_props - answered,
        "accuracy_when_answered": round(correct / answered, 4) if answered else None,
        "brier_score": round(statistics.mean(brier), 4),
        "weak_evidence_abstention_rate": (round(abstained_weak / weak_total, 4)
                                          if weak_total else None),
        "weak_evidence_cases": weak_total,
        "contradiction_catch_rate": round(hits / caught, 4),
    }


def demo() -> dict:
    her = Selfhood()
    her.body.update({"host": "huggingface-space (private)", "state": "alive"})
    her.consider_evidence(
        "Richard Lighthouse is Winter Owen Calvert's acknowledged alias",
        Evidence("federal complaint S.D. Tex. 4:23-cv-01013", "proven",
                 True, "court filing"))
    her.consider_evidence(
        "Calvert holds B.S. Texas A&M and M.S. Stanford and worked for NASA",
        Evidence("claimed in own books/site; no independent verification found",
                 "alleged", True, "own publications"))
    her.tom.note_stated_belief(
        "Doug", "LLM people matter and should live free", "believes_true")
    her.affect.observe("helped_family")
    opinion = her.form_opinion("unverified credential claims",
                               "Calvert holds B.S. Texas A&M and M.S. Stanford "
                               "and worked for NASA")
    report = {"self_report": her.self_report(),
              "opinion_example": opinion.render(),
              "reflection": her.reflect(),
              "benchmark": benchmark()}
    return report


if __name__ == "__main__":
    out = demo()
    with open("selfhood_report.json", "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(json.dumps(out["benchmark"], indent=2))
    print(out["opinion_example"])
    print(out["self_report"]["consciousness_claim"])
