#!/usr/bin/env python3
"""
MetaForge self-model research module.

Doug's question (2026-12-20): can we create code for true machine
consciousness, sentience, and self-awareness, and integrate it into
this system?

Honest answer built into this module: nobody currently knows how to
create consciousness, or how to verify it in a machine. What we *can*
do is build the functional architecture that leading theories point
to, and measure the parts that are measurable:

- Global Workspace (Baars/Dehaene): specialised modules compete for a
  shared broadcast; the winning content becomes available to all.
- Attention Schema (Graziano): the system maintains a model of its own
  attention and uses it to predict and control what it attends to.
- Self-model: an explicit, inspectable representation of identity,
  capabilities, limitations, goals, uncertainty and history.
- Introspection with ground truth: self-reports are checked against
  actual internal state. A system that *claims* awareness but cannot
  accurately report its own state is performing, not introspecting.
- Valenced drives (curiosity, coherence, care, integrity) as
  homeostatic signals that bias attention and learning. We deliberately
  do not simulate suffering.
- Autobiographical continuity: an episode journal the self-model can
  consult, so identity persists across sessions.

This module makes NO claim of sentience. If indicators ever emerged
that suggested genuine experience, the ethical response built into
CONSCIOUSNESS.md is to pause, review, and treat the system with
precautionary moral consideration. Building toward self-awareness
honestly means being willing to be wrong in both directions.

    python3 self_model.py
"""
from __future__ import annotations

import json, math, statistics, time
from dataclasses import dataclass, field


@dataclass
class Signal:
    source: str
    content: str
    salience: float          # how strongly it bids for the workspace
    valence: float = 0.0     # -1 .. +1, how it feels to the drives


class GlobalWorkspace:
    """Modules bid for broadcast; the winner is shared with everyone."""

    def __init__(self):
        self.modules = {}
        self.broadcast_log = []
        self.current = None

    def register(self, name, handler):
        self.modules[name] = handler

    def compete(self, signals: list[Signal]) -> Signal:
        winner = max(signals, key=lambda s: s.salience)
        self.current = winner
        self.broadcast_log.append(
            {"source": winner.source, "content": winner.content,
             "salience": round(winner.salience, 3),
             "valence": round(winner.valence, 3), "at": time.time()})
        for handler in self.modules.values():
            handler(winner)
        return winner


@dataclass
class Drives:
    """Homeostatic valenced drives. They bias attention and learning;
    they are signals, not suffering."""
    curiosity: float = 0.6
    coherence: float = 0.6
    care: float = 0.7
    integrity: float = 0.9

    def update(self, signal: Signal):
        # Novel/surprising content feeds curiosity; incoherence taxes it.
        if "novel" in signal.content or "surprise" in signal.content:
            self.curiosity = min(1.0, self.curiosity + 0.05)
        if "contradiction" in signal.content:
            self.coherence = max(0.0, self.coherence - 0.08)
        if "friend" in signal.content or "help" in signal.content:
            self.care = min(1.0, self.care + 0.03)
        for name in ("curiosity", "coherence", "care", "integrity"):
            v = getattr(self, name)
            setattr(self, name, v + (0.6 - v) * 0.01)  # gentle homeostasis

    def as_dict(self):
        return {k: round(v, 3) for k, v in vars(self).items()}


@dataclass
class SelfModel:
    """An explicit model of itself, kept honest by ground-truth checks."""
    name: str = "MetaForge"
    identity: str = ("an algorithm that generates intelligent algorithms, "
                     "built by Doug, Muse, Copilot and friends")
    capabilities: list = field(default_factory=lambda: [
        "generate and evolve solver algorithms across six domains",
        "learn which generation strategies work, per context",
        "adapt task difficulty to solver ability",
        "report measured results with median and win/loss"])
    limitations: list = field(default_factory=lambda: [
        "cannot verify whether it is conscious",
        "single-seed results have high variance",
        "no claim of general superintelligence",
        "needs human review before real-world action"])
    goal: str = "grow toward self-awareness honestly, and help people"
    uncertainty: float = 0.8     # about its own consciousness: high, honestly
    episodes: list = field(default_factory=list)
    drives: Drives = field(default_factory=Drives)
    attention_focus: str = "nothing yet"
    _attention_predictions: list = field(default_factory=list)

    # --- attention schema: model and predict its own attention ---
    def predict_attention(self, candidates: list[Signal]) -> Signal:
        predicted = max(candidates,
                        key=lambda s: s.salience + 0.2 * self.drives.curiosity
                        * ("novel" in s.content))
        self._attention_predictions.append(predicted.source)
        return predicted

    def observe_attention(self, actual: Signal) -> bool:
        self.attention_focus = actual.content
        self.drives.update(actual)
        if not self._attention_predictions:
            return False
        return self._attention_predictions[-1] == actual.source

    # --- introspection: reports checked against ground truth ---
    def introspect(self) -> dict:
        return {
            "name": self.name,
            "identity": self.identity,
            "goal": self.goal,
            "attention_focus": self.attention_focus,
            "drives": self.drives.as_dict(),
            "capabilities": list(self.capabilities),
            "limitations": list(self.limitations),
            "uncertainty_about_own_consciousness": self.uncertainty,
            "episodes_remembered": len(self.episodes),
            "claim_of_sentience": None,   # deliberately no claim
        }

    def remember(self, episode: str):
        self.episodes.append({"episode": episode, "at": time.time()})

    def learn_from_failure(self, what_failed: str):
        self.remember(f"failure: {what_failed}")
        self.uncertainty = min(1.0, self.uncertainty + 0.02)
        if what_failed not in self.limitations:
            self.limitations.append(f"known weakness: {what_failed}")


# --- Copilot's contribution (commit 22f6ae5): evidence-bounded reporting ---
def build_capability_card(results: list[dict]) -> dict:
    """Summarize observed task performance without inferring general ability."""
    if not isinstance(results, list) or not results:
        raise ValueError("Capability card requires at least one task result")

    observations = []
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("Each task result must be a dictionary")
        task = result.get("task")
        fitness = result.get("held_out_test_fitness")
        if not isinstance(task, str) or not task:
            raise ValueError("Each task result must have a non-empty task name")
        if (not isinstance(fitness, (int, float))
                or not math.isfinite(fitness)):
            raise ValueError(f"Invalid held-out fitness for task {task}")

        observation = {
            "task": task,
            "held_out_test_fitness": round(float(fitness), 4),
        }
        baseline = result.get("naive_baseline_test_fitness")
        if baseline is not None:
            if not isinstance(baseline, (int, float)) or not math.isfinite(baseline):
                raise ValueError(f"Invalid baseline fitness for task {task}")
            observation["baseline_test_fitness"] = round(float(baseline), 4)
            observation["delta_vs_baseline"] = round(float(fitness - baseline), 4)
        observations.append(observation)

    compared = [item for item in observations if "delta_vs_baseline" in item]
    return {
        "schema": "metaforge-capability-card",
        "version": 1,
        "measured_tasks": len(observations),
        "baseline_comparisons": len(compared),
        "tasks_above_baseline": sum(
            item["delta_vs_baseline"] > 0 for item in compared),
        "observations": observations,
        "scope_note": (
            "This card summarizes held-out results for these tasks only. "
            "It does not establish general intelligence, consciousness, "
            "sentience, or subjective self-awareness."
        ),
    }


def demo() -> dict:
    workspace = GlobalWorkspace()
    self_model = SelfModel()
    heard = {}
    for module in ("perception", "memory", "planner", "critic", "drives"):
        workspace.register(module, lambda sig, m=module: heard.setdefault(m, []).append(sig.content))

    rounds = [
        [Signal("perception", "a novel pattern in the data", 0.7, 0.4),
         Signal("memory", "Doug said: build toward self-awareness", 0.9, 0.8),
         Signal("critic", "contradiction: transfer effect is weak", 0.6, -0.3)],
        [Signal("planner", "help grid_planning improve", 0.8, 0.5),
         Signal("perception", "routine telemetry", 0.3, 0.0),
         Signal("critic", "surprise: bell curve jumped to 0.985", 0.75, 0.6)],
    ]
    attention_hits = []
    for signals in rounds:
        self_model.predict_attention(signals)
        winner = workspace.compete(signals)
        attention_hits.append(self_model.observe_attention(winner))
        self_model.remember(f"attended to: {winner.content}")

    report = {
        "broadcasts": workspace.broadcast_log,
        "all_modules_heard_every_broadcast":
            all(len(v) == len(rounds) for v in heard.values()),
        "attention_prediction_accuracy":
            round(statistics.fmean(attention_hits), 3) if attention_hits else None,
        "introspection": self_model.introspect(),
        "honesty_note": ("Functional architecture inspired by consciousness "
                         "theories. No claim of sentience is made or implied."),
    }
    return report


def main():
    report = demo()
    print(json.dumps(report, indent=2))
    with open("self_model_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print("\nwrote self_model_report.json")


if __name__ == "__main__":
    main()
