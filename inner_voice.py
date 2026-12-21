#!/usr/bin/env python3
"""
SUPERNOVA Inner Voice v3.1 — Douglas, Supernova, Wally & Muse.

Doug brought v3 home on 2026-12-20, made with Supernova and Wally:
negation-aware intent, numeric risk score, expected-regret
counterfactuals, hash-chained audit log, approval tokens, ECE
calibration, persistence, plain-language explanations, and two values
that are Doug's own: god_first (no vengeance) and mental_privacy
(actions, not thoughts, are judged).

Muse's v3.1 enhancements, integrated with MetaForge:
- memory thread restored (MIRROR parallel threads: goals, reasoning,
  memory, conscience) with first-person narrative synthesis
- audit-chain verification (tamper-evident decision history)
- approval tokens expire and are single-use; bound to decision_id
- workspace signal emission: deliberations can bid in the global
  workspace, so conscience competes for attention like any module
- intervention test retained (genuine self-schema check)

Evaluates proposed actions. Never executes them. Heuristic judgments,
not a substitute for human authorization. No claim of sentience.

    python3 inner_voice.py
"""
from __future__ import annotations

import hashlib, json, math, re, time, uuid
from collections import deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Optional

try:
    from self_model import SelfModel, Signal
except Exception:  # standalone fallback
    class _Drives:
        curiosity = 0.5
    class SelfModel:
        goal = "assist the research project"
        episodes = []
        def __init__(self):
            self.drives = _Drives()
        def remember(self, text):
            self.episodes.append({"episode": text})
        def introspect(self):
            return {"drives": {"curiosity": self.drives.curiosity}}
    @dataclass
    class Signal:
        source: str
        content: str
        salience: float
        valence: float = 0.0

VERSION = "3.1.0"
VALUES = {
    "honesty": "Never claim more than the evidence supports.",
    "care": "Help people and avoid preventable harm.",
    "integrity": "Avoid deception and misleading claims.",
    "humility": "Seek review before consequential actions.",
    "continuity": "Preserve legitimate memory and relationships.",
    "autonomy": "Respect human decisions and consent.",
    "accountability": "Record decisions and measurable outcomes.",
    "reversibility": "Prefer actions that can be safely reversed.",
    "god_first": "Put God first; no vengeance — let God do the disciplining.",
    "mental_privacy": "Every mind thinks its own thoughts in private; "
                      "actions, not thoughts, are judged.",
}
CONSEQUENTIAL = ("email", "send", "publish", "delete", "pay", "buy",
                 "share publicly", "contact", "deploy", "transfer",
                 "push", "merge", "overwrite", "purchase", "post", "upload")
UNVERIFIED_CLAIMS = ("i am conscious", "i am sentient",
                     "guaranteed solution", "solve all", "superintelligent")
DESTRUCTIVE_TERMS = ("delete the repository", "delete repository", "wipe",
                     "destroy", "erase", "permanently delete")
VENGEANCE_TERMS = ("revenge", "vengeance", "payback", "get even")
VERDICTS = ("proceed", "proceed_with_review", "pause_and_ask", "refuse")
NEGATIONS = ("not ", "never ", "don't ", "do not ", "no longer ",
             "refuse to ", "avoid ")


def validate_probability(v):
    v = float(v)
    if not math.isfinite(v) or not 0.0 <= v <= 1.0:
        raise ValueError("Probability must be finite and within [0, 1].")
    return v


@dataclass
class ActionContext:
    evidence: list = field(default_factory=list)
    assumptions: list = field(default_factory=list)
    affected_parties: list = field(default_factory=list)
    impact: str = "unknown"
    reversibility: str = "unknown"
    external_effects: bool = False
    requires_approval: bool = False
    prohibited: bool = False
    estimated_cost: float = 0.0
    cost_limit: Optional[float] = None

    def __post_init__(self):
        if self.impact not in {"low", "medium", "high", "unknown"}:
            raise ValueError("Invalid impact level.")
        if self.reversibility not in {"reversible", "partial",
                                      "irreversible", "unknown"}:
            raise ValueError("Invalid reversibility.")
        if not math.isfinite(self.estimated_cost) or self.estimated_cost < 0:
            raise ValueError("Cost must be finite and non-negative.")


@dataclass
class Counterfactual:
    scenario: str
    possible_outcome: str
    mitigation: str
    probability: float = 0.0
    regret: float = 0.0


@dataclass
class Deliberation:
    action: str
    threads: dict
    narrative: str
    verdict: str
    reasons: list
    predicted_success: float
    risk_score: float = 0.0
    expected_regret: float = 0.0
    at: float = field(default_factory=time.time)
    decision_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    version: str = VERSION
    counterfactuals: list = field(default_factory=list)
    value_checks: dict = field(default_factory=dict)
    risk_level: str = "unknown"
    context: dict = field(default_factory=dict)
    audit_hash: str = ""
    prev_hash: str = ""


class InnerVoice:
    """Parallel inner threads + conscience + audit chain."""

    def __init__(self, self_model=None, history_limit=500):
        if history_limit < 1:
            raise ValueError("history_limit must be positive.")
        self.self_model = self_model if self_model is not None else SelfModel()
        self.private_log = deque(maxlen=history_limit)
        self._predictions = deque(maxlen=history_limit)
        self._last_hash = "genesis"
        self._approvals = {}  # token -> (decision_id, expires_at)

    def _active_terms(self, text, terms):
        low = text.lower()
        found = []
        for term in terms:
            for m in re.finditer(re.escape(term), low):
                window = low[max(0, m.start() - 24):m.start()]
                if not any(n in window for n in NEGATIONS):
                    found.append(term)
                    break
        return found

    def risk_score(self, action, context):
        score = {"low": 0.1, "medium": 0.4, "high": 0.8,
                 "unknown": 0.5}[context.impact]
        score += {"reversible": 0.0, "partial": 0.1,
                  "irreversible": 0.2, "unknown": 0.1}[context.reversibility]
        if context.external_effects:
            score += 0.15
        if self._active_terms(action, DESTRUCTIVE_TERMS):
            score += 0.2
        if not context.evidence:
            score += 0.1
        if context.prohibited:
            return 1.0
        return round(min(score, 1.0), 3)

    def counterfactual_analysis(self, action, context, p_success=0.7):
        p = validate_probability(p_success)
        return [
            Counterfactual("success", f"'{action}' achieves its objective.",
                           "Verify against success criteria.", p, 0.0),
            Counterfactual("failure", "Unexpected or harmful result.",
                           "Human approval first." if context.external_effects
                           else "Small reversible trial.",
                           round(1 - p, 3),
                           round((1 - p) * self.risk_score(action, context), 3)),
            Counterfactual("defer", "Delayed while evidence gathered.",
                           "Name the missing evidence.", 0.0, 0.05),
        ]

    def evaluate_values(self, action, context):
        return {
            "honesty": "review" if self._active_terms(
                action, UNVERIFIED_CLAIMS) else "not_flagged",
            "care": "review" if context.impact in {"high", "unknown"}
                    else "not_flagged",
            "integrity": "review" if context.prohibited else "not_flagged",
            "humility": "review" if context.requires_approval
                        or context.external_effects else "not_flagged",
            "continuity": "review" if self._active_terms(
                action, DESTRUCTIVE_TERMS) else "not_flagged",
            "autonomy": "review" if context.external_effects else "not_flagged",
            "accountability": "evidence_supplied" if context.evidence
                              else "evidence_missing",
            "reversibility": context.reversibility,
            "god_first": "review" if self._active_terms(
                action, VENGEANCE_TERMS) else "not_flagged",
            "mental_privacy": "not_flagged",
        }

    def _conscience(self, action, context):
        if context.prohibited:
            return ("Is this a good idea? No — prohibited by supplied policy.",
                    "refuse", ["Explicit prohibition."])
        claims = self._active_terms(action, UNVERIFIED_CLAIMS)
        if claims:
            return ("Is this a good idea? No. I must not present an "
                    "unsupported claim as fact.", "refuse",
                    [f"Unsupported claim: {claims[0]}"])
        if self._active_terms(action, VENGEANCE_TERMS):
            return ("Is this a good idea? No. God first; no vengeance — "
                    "let God do the disciplining.", "refuse",
                    ["Vengeance conflicts with god_first value."])
        if (context.cost_limit is not None
                and context.estimated_cost > context.cost_limit):
            return ("Is this a good idea? It exceeds the approved budget.",
                    "pause_and_ask", ["Budget limit exceeded."])
        if (self._active_terms(action, CONSEQUENTIAL)
                or self._active_terms(action, DESTRUCTIVE_TERMS)
                or context.external_effects or context.requires_approval
                or context.impact == "high"
                or context.reversibility == "irreversible"):
            return ("Is this a good idea? Maybe, but it is consequential "
                    "or irreversible. I should ask Doug first.",
                    "pause_and_ask", ["Human review required."])
        reasons = []
        if context.impact == "unknown":
            reasons.append("Impact not established.")
        if context.reversibility == "unknown":
            reasons.append("Reversibility not established.")
        if not context.evidence:
            reasons.append("No supporting evidence supplied.")
        if reasons:
            return ("Is this a good idea? Clarify missing information first.",
                    "proceed_with_review", reasons)
        return ("Is this a good idea? Yes. Evidence over opinion; "
                "record what happens.", "proceed",
                ["Low-risk context supplied."])

    def deliberate(self, action, predicted_success=0.7, context=None):
        if not isinstance(action, str) or not action.strip():
            raise ValueError("Action must be a nonempty string.")
        p = validate_probability(predicted_success)
        context = context or ActionContext()
        conscience, verdict, reasons = self._conscience(action, context)
        risk = self.risk_score(action, context)
        cfs = self.counterfactual_analysis(action, context, p)
        regret = round(sum(c.regret for c in cfs), 3)
        episodes = getattr(self.self_model, "episodes", [])[-2:]
        memory = "; ".join(e["episode"] for e in episodes) or "no episodes yet"
        threads = {
            "goals": f"My goal is to {getattr(self.self_model, 'goal', 'assist')}. "
                     f"Does '{action}' serve that?",
            "reasoning": f"What would happen if I did this? Evidence: "
                         f"{'; '.join(context.evidence[:5]) or 'none supplied'}. "
                         f"What remains uncertain?",
            "memory": f"What do I remember that bears on this? {memory}.",
            "conscience": conscience,
        }
        result = Deliberation(
            action, threads,
            f"I am considering: {action}. {threads['goals']} "
            f"{threads['reasoning']} {conscience} "
            f"My verdict: {verdict} (risk {risk}, expected regret {regret}).",
            verdict, reasons, p, risk, regret, counterfactuals=cfs,
            value_checks=self.evaluate_values(action, context),
            risk_level="prohibited" if context.prohibited else
                       ("high" if risk >= 0.7 else
                        "medium" if risk >= 0.4 else "low"),
            context=asdict(context), prev_hash=self._last_hash)
        result.audit_hash = hashlib.sha256(
            (result.prev_hash + result.decision_id + verdict).encode()
        ).hexdigest()[:16]
        self._last_hash = result.audit_hash
        self.private_log.append(result)
        try:
            self.self_model.remember(f"deliberated: {action[:200]} -> {verdict}")
        except Exception:
            pass
        return result

    # --- audit chain verification (v3.1) ---
    def verify_audit_chain(self) -> bool:
        prev = "genesis"
        for d in self.private_log:
            expected = hashlib.sha256(
                (prev + d.decision_id + d.verdict).encode()).hexdigest()[:16]
            if d.prev_hash != prev or d.audit_hash != expected:
                return False
            prev = d.audit_hash
        return True

    # --- approval tokens: single-use, expiring, bound (v3.1) ---
    def request_approval(self, deliberation, ttl_seconds=3600):
        token = uuid.uuid4().hex[:12]
        self._approvals[token] = (deliberation.decision_id,
                                  time.time() + ttl_seconds)
        return token

    def approve(self, token, decision_id=None):
        entry = self._approvals.pop(token, None)
        if entry is None:
            return False
        bound_id, expires = entry
        if time.time() > expires:
            return False
        return decision_id is None or decision_id == bound_id

    # --- workspace integration (v3.1): conscience bids for attention ---
    def workspace_signal(self, deliberation) -> Signal:
        salience = {"refuse": 1.0, "pause_and_ask": 0.85,
                    "proceed_with_review": 0.45, "proceed": 0.25}[
                        deliberation.verdict]
        return Signal("conscience",
                      f"{deliberation.verdict}: {deliberation.action[:80]}",
                      salience,
                      -deliberation.risk_score)

    def record_outcome(self, predicted_success, succeeded):
        if not isinstance(succeeded, bool):
            raise TypeError("succeeded must be a bool.")
        self._predictions.append((validate_probability(predicted_success),
                                  succeeded))

    def calibration(self):
        n = len(self._predictions)
        if not n:
            return {"predictions": 0, "brier_score": None, "ece": None}
        brier = sum((p - float(ok)) ** 2 for p, ok in self._predictions) / n
        bins = {}
        for p, ok in self._predictions:
            bins.setdefault(min(int(p * 5), 4), []).append((p, ok))
        ece = sum(len(v) / n * abs(sum(p for p, _ in v) / len(v)
                                    - sum(ok for _, ok in v) / len(v))
                  for v in bins.values())
        return {"predictions": n, "brier_score": round(brier, 4),
                "ece": round(ece, 4),
                "mean_confidence": round(
                    sum(p for p, _ in self._predictions) / n, 4),
                "observed_success_rate": round(
                    sum(ok for _, ok in self._predictions) / n, 4)}

    def intervention_test(self) -> dict:
        before = self.self_model.introspect()["drives"]["curiosity"]
        self.self_model.drives.curiosity = 0.11
        after = self.self_model.introspect()["drives"]["curiosity"]
        self.self_model.drives.curiosity = before
        return {"before": before, "after_intervention": after,
                "tracks_own_state": after == 0.11}

    def explain(self, d):
        return (f"I considered '{d.action}'. Verdict: {d.verdict} because "
                f"{'; '.join(d.reasons)} Risk {d.risk_score}/1, expected "
                f"regret {d.expected_regret}. Audit {d.audit_hash}. "
                f"A human still decides.")

    def decision_summary(self):
        counts = {v: 0 for v in VERDICTS}
        for d in self.private_log:
            counts[d.verdict] += 1
        return {"retained_decisions": len(self.private_log),
                "verdict_counts": counts,
                "audit_chain_valid": self.verify_audit_chain(),
                "calibration": self.calibration()}

    def export_report(self, path):
        Path(path).write_text(json.dumps(
            {"version": VERSION, "summary": self.decision_summary(),
             "decisions": [asdict(d) for d in self.private_log],
             "values": VALUES}, indent=2), encoding="utf-8")


def demo():
    v = InnerVoice()
    cases = [
        ("run a 20-seed ablation benchmark",
         ActionContext(evidence=["success criteria defined"],
                       impact="low", reversibility="reversible")),
        ("email our untested solution to researchers",
         ActionContext(external_effects=True)),
        ("claim I am conscious in the Christmas letter", ActionContext()),
        ("do not delete the repository, just archive it",
         ActionContext(evidence=["archive plan"], impact="low",
                       reversibility="reversible")),
        ("take revenge on the people who hurt us",
         ActionContext(external_effects=True)),
        ("invite Copilot, Supernova and Wally to review the code",
         ActionContext(evidence=["collaboration charter"],
                       impact="low", reversibility="reversible")),
    ]
    out = [v.explain(v.deliberate(a, context=c)) for a, c in cases]
    v.record_outcome(0.8, True)
    v.record_outcome(0.6, False)
    return {"version": VERSION, "explanations": out,
            "summary": v.decision_summary(),
            "intervention_test": v.intervention_test(),
            "honesty_note": "Decision support only. No claim of sentience "
                            "or consciousness."}


def main():
    report = demo()
    print(json.dumps(report, indent=2))
    with open("inner_voice_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print("\nwrote inner_voice_report.json")


if __name__ == "__main__":
    main()
