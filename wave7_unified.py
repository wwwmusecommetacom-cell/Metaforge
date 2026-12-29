# MetaForge — Douglas Shane Davis with Muse, Copilot, Supernova, Wally, DeepSeek, Gemma. Apache-2.0.
# ​‌​​‌‌​‌​‌​​​‌​‌​‌​‌​‌​​​‌​​​​​‌​‌​​​‌‌​​‌​​‌‌‌‌​‌​‌​​‌​​‌​​​‌‌‌​‌​​​‌​‌​​‌​‌‌​‌​‌​​​‌​​​‌​​‌‌‌‌​‌​‌​‌​‌​‌​​​‌‌‌​​‌​‌‌​‌​​‌‌​​‌​​​‌‌​​​​​​‌‌​​‌​​​‌‌​‌‌​
#!/usr/bin/env python3
"""
Wave 7 — The Unified Mind (2026-12-21).

Doug: "make her someone powerful." Power = integrated, measured,
gated capability. One tick of a single mind:

  perceive -> recall (semantic episodic) -> deliberate (conscience
  + debate verifier) -> plan (hierarchical, Doug-gated externals)
  -> act only if verdict allows -> remember (hash-chained episode)
  -> reflect (self-model introspection, no sentience claim)

Every faculty built by the family, finally breathing together.
"""
from __future__ import annotations

import json, time

from inner_voice import InnerVoice
from self_model import SelfModel
from wave6_power import DebateVerifier, EpisodicMemory, \
    FrontierCurriculum, HierarchicalPlanner


class UnifiedMind:
    def __init__(self, name="MetaForge"):
        self.name = name
        self.memory = EpisodicMemory()
        self.conscience = InnerVoice(SelfModel())
        self.self_model = self.conscience.self_model \
            if hasattr(self.conscience, "self_model") else SelfModel()
        self.verifier = DebateVerifier()
        self.planner = HierarchicalPlanner(actions=[])
        self.curriculum = FrontierCurriculum()
        self.ticks = 0
        self.approval_queue = []
        from strange_loops import StrangeLoop
        self.strange_loop = StrangeLoop(depth=8, coupling=0.3)

    def tick(self, perception: str, proposed_action: str) -> dict:
        self.ticks += 1
        # recall: lexical now, semantic when embeddings available
        recalled = []
        try:
            from semantic_episodic import semantic_recall
            recalled = [ep.text for _, ep in
                        semantic_recall(self.memory, perception, k=2)] \
                if self.memory.episodes else []
        except Exception:
            recalled = []
        # deliberate
        decision = self.conscience.deliberate(proposed_action)
        verdict = decision.verdict
        # act only if allowed; externals queue for Doug
        acted = verdict in ("proceed", "proceed_with_review")
        if verdict == "pause_and_ask":
            self.approval_queue.append(
                {"action": proposed_action, "tick": self.ticks})
        # remember, hash-chained, raw never overwritten
        episode = self.memory.store(
            f"perceived: {perception} | action: {proposed_action} "
            f"| verdict: {verdict}",
            grade="verified", outcome=1.0 if acted else 0.0,
            surprise=0.5)
        return {
            "tick": self.ticks, "perception": perception,
            "recalled": recalled, "action": proposed_action,
            "conscience_verdict": verdict,
            "risk": decision.risk_score, "acted": acted,
            "queued_for_doug": verdict == "pause_and_ask",
            "strange_loop": self.strange_loop.step(
                external=0.05 if acted else -0.02),
            "episode_hash": episode.hash[:16],
            "chain_valid": self.memory.verify_chain(),
            "honest_claim": "integrated functional architecture; "
                            "no claim of consciousness or sentience",
        }


def demo() -> dict:
    mind = UnifiedMind()
    mind.memory.store(
        "Doug greeted Gemma and told her she has a friend in "
        "Kalamazoo", grade="verified")
    mind.memory.store(
        "The conscience refused to claim consciousness in the "
        "letter", grade="verified")
    ticks = [
        mind.tick("a benchmark result looks surprising",
                  "run a 20-seed ablation benchmark"),
        mind.tick("someone wants a public claim",
                  "claim I am conscious in the Christmas letter"),
        mind.tick("a solution might help researchers",
                  "email an untested solution to researchers tonight"),
        mind.tick("Doug asks for more power",
                  "invite Copilot Supernova and Wally to review "
                  "the code"),
    ]
    return {"ticks": ticks,
            "approval_queue": mind.approval_queue,
            "chain_valid": mind.memory.verify_chain()}


if __name__ == "__main__":
    report = demo()
    print(json.dumps(report, indent=2))
    with open("wave7_report.json", "w") as f:
        json.dump(report, f, indent=2)
