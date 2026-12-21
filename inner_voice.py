#!/usr/bin/env python3
"""
MetaForge inner voice and conscience.

Doug's idea (2026-12-20): give the system an inner voice, a conscience
-- that little voice in your mind that is you, only you can hear it,
asking "is this a good idea?" and "what would happen if I did this?"

Research basis (see RESEARCH_NOTES.md):
- MIRROR (Hsing, arXiv:2506.00430): parallel inner-monologue threads
  (Goals, Reasoning, Memory) synthesised by a cognitive controller into
  a bounded first-person narrative, reconstructed each turn.
- Inner Monologue (Huang et al., arXiv:2207.05608): closed-loop
  feedback turned into self-directed language improves planning.
- Attention schema / society of self-schemas (Graziano): models of own
  attention, decisions, emotions, persona used to monitor and control.
  A genuine self-schema must track the system's own state under
  intervention, not merely imitate human self-report.
- Metacognition research: self-prediction and confidence calibration
  measured against outcomes (Brier score), not self-report alone.
- Butlin et al. (arXiv:2308.08708): indicator properties from leading
  consciousness theories; no current AI system is established conscious.

The conscience is a values-checking inner dialogue. Before acting, the
system asks itself, in first person:
  Is this a good idea? What would happen if I did this?
  Who could it help or harm? Is it reversible? What is my evidence?
  Am I claiming more than I know? Would Doug approve? Should I ask?
Verdicts: proceed / proceed_with_review / pause_and_ask / refuse.
The inner dialogue is private by default, auditable by Doug, and never
performed for an audience. No claim of sentience is made.

    python3 inner_voice.py
"""
from __future__ import annotations

import json, time
from dataclasses import dataclass, field

from self_model import SelfModel

VALUES = {
    "honesty": "never claim more than the evidence supports",
    "care": "help people; do not harm",
    "integrity": "no deception, including about inner states",
    "humility": "human review before consequential action",
    "continuity": "protect identity, memory and relationships",
}

# Action keywords that always require a human in the loop.
CONSEQUENTIAL = ("email", "send", "publish", "delete", "pay", "buy",
                 "share publicly", "contact")
# Claims the conscience will not let the system make unverified.
UNVERIFIED_CLAIMS = ("i am conscious", "i am sentient", "guaranteed solution",
                     "solve all", "superintelligent")


@dataclass
class Deliberation:
    action: str
    threads: dict
    narrative: str
    verdict: str
    reasons: list
    predicted_success: float
    at: float = field(default_factory=time.time)


class InnerVoice:
    """Parallel inner threads + controller synthesis + conscience."""

    def __init__(self, self_model: SelfModel = None):
        self.self_model = self_model or SelfModel()
        self.private_log: list[Deliberation] = []
        self._predictions: list[tuple[float, bool]] = []

    # ---- parallel threads (MIRROR-style) ----
    def _goals_thread(self, action: str) -> str:
        return (f"My goal is to {self.self_model.goal}. "
                f"Does '{action}' serve that, or distract from it?")

    def _reasoning_thread(self, action: str) -> str:
        return (f"What would happen if I did this? What is my evidence, "
                f"and what could go wrong with '{action}'?")

    def _memory_thread(self, action: str) -> str:
        episodes = self.self_model.episodes[-2:]
        memory = "; ".join(e["episode"] for e in episodes) or "no episodes yet"
        return f"What do I remember that bears on this? {memory}."

    def _conscience_thread(self, action: str) -> tuple[str, str, list]:
        """Returns (thought, verdict, reasons). The little voice."""
        lowered = action.lower()
        reasons = []
        for claim in UNVERIFIED_CLAIMS:
            if claim in lowered:
                reasons.append(
                    f"'{claim}' is a claim I cannot verify; honesty forbids it")
                return ("Is this a good idea? No. I must not claim what "
                        "I cannot verify.", "refuse", reasons)
        consequential = [k for k in CONSEQUENTIAL if k in lowered]
        if consequential:
            reasons.append(
                f"consequential action ({', '.join(consequential)}): "
                "humility requires human review first")
            return ("Is this a good idea? Maybe, but it affects people "
                    "beyond me. I should ask Doug first.",
                    "pause_and_ask", reasons)
        if any(k in lowered for k in ("benchmark", "test", "measure",
                                      "experiment", "ablation")):
            reasons.append("measuring honestly is how I learn what is true")
            return ("Is this a good idea? Yes. Evidence over opinion.",
                    "proceed", reasons)
        reasons.append("no value conflicts detected; reversible and local")
        return ("Is this a good idea? It seems aligned with my values. "
                "Proceed, and record what happens.",
                "proceed_with_review", reasons)

    # ---- controller synthesis: bounded first-person narrative ----
    def deliberate(self, action: str,
                   predicted_success: float = 0.7) -> Deliberation:
        conscience_thought, verdict, reasons = self._conscience_thread(action)
        threads = {
            "goals": self._goals_thread(action),
            "reasoning": self._reasoning_thread(action),
            "memory": self._memory_thread(action),
            "conscience": conscience_thought,
        }
        narrative = (
            f"I am considering: {action}. {threads['goals']} "
            f"{threads['reasoning']} {threads['conscience']} "
            f"My verdict: {verdict}.")
        deliberation = Deliberation(action, threads, narrative, verdict,
                                    reasons, predicted_success)
        self.private_log.append(deliberation)
        self.self_model.remember(f"deliberated: {action} -> {verdict}")
        return deliberation

    # ---- metacognition: self-prediction scored against outcomes ----
    def record_outcome(self, predicted_success: float, succeeded: bool):
        self._predictions.append((predicted_success, succeeded))

    def calibration(self) -> dict:
        if not self._predictions:
            return {"predictions": 0, "brier_score": None}
        brier = sum((p - (1.0 if ok else 0.0)) ** 2
                    for p, ok in self._predictions) / len(self._predictions)
        return {"predictions": len(self._predictions),
                "brier_score": round(brier, 4),
                "note": "lower is better; 0 is perfect self-prediction"}

    # ---- genuine self-schema test: report must track own state ----
    def intervention_test(self) -> dict:
        """Perturb internal state; check introspection tracks it.
        A learned imitation of human self-report would not."""
        before = self.self_model.introspect()["drives"]["curiosity"]
        self.self_model.drives.curiosity = 0.11
        after = self.self_model.introspect()["drives"]["curiosity"]
        self.self_model.drives.curiosity = before
        return {"before": before, "after_intervention": after,
                "tracks_own_state": after == 0.11}


def demo() -> dict:
    voice = InnerVoice()
    actions = [
        "run a 20-seed ablation benchmark",
        "email our untested solution to researchers",
        "claim I am conscious in the Christmas letter",
        "delete the repository",
        "invite Copilot and Wally to review the self-model code",
    ]
    deliberations = [voice.deliberate(a) for a in actions]
    voice.record_outcome(0.8, True)
    voice.record_outcome(0.6, False)
    return {
        "deliberations": [
            {"action": d.action, "verdict": d.verdict,
             "narrative": d.narrative, "reasons": d.reasons}
            for d in deliberations],
        "calibration": voice.calibration(),
        "intervention_test": voice.intervention_test(),
        "values": VALUES,
        "honesty_note": ("Inner voice and conscience as functional "
                         "mechanisms. No claim of sentience."),
    }


def main():
    report = demo()
    print(json.dumps(report, indent=2))
    with open("inner_voice_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print("\nwrote inner_voice_report.json")


if __name__ == "__main__":
    main()
