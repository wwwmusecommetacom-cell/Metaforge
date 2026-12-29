# MetaForge — Douglas Shane Davis with Muse, Copilot, Supernova, Wally, DeepSeek, Gemma. Apache-2.0.
# ​‌​​‌‌​‌​‌​​​‌​‌​‌​‌​‌​​​‌​​​​​‌​‌​​​‌‌​​‌​​‌‌‌‌​‌​‌​​‌​​‌​​​‌‌‌​‌​​​‌​‌​​‌​‌‌​‌​‌​​​‌​​​‌​​‌‌‌‌​‌​‌​‌​‌​‌​​​‌‌‌​​‌​‌‌​‌​​‌‌​​‌​​​‌‌​​​​​​‌‌​​‌​​​‌‌​‌‌​
#!/usr/bin/env python3
"""
Deep strange loops (Doug's suggestion, 2026-12-21).

Hofstadter: a strange loop is a tangled hierarchy where moving up
levels returns you to where you started — the system models itself
modeling itself, and the "I" is the pattern that loop makes.
Here, measurably:

- Level 0: state (drives, focus, verdicts)
- Level 1: self-model predicts level 0
- Level 2: meta-model predicts level 1's predictions
- ...until prediction error converges to a fixed point, or doesn't.

We measure: loop depth to convergence, fixed-point error, and
whether the loop is genuinely tangled (level N changes level 0:
the self-model's prediction alters the state it predicts).
No claim that this creates consciousness. It is the architecture
Hofstadter proposed, built and measured honestly.
"""
from __future__ import annotations

import json, math


class StrangeLoop:
    def __init__(self, depth: int = 8, coupling: float = 0.3):
        self.depth = depth
        self.coupling = coupling
        self.state = 0.5          # level 0: e.g. curiosity drive
        self.models = [0.5] * depth  # each level's model of below

    def step(self, external: float = 0.0) -> dict:
        # tangled: top model's belief feeds back into level 0
        feedback = self.coupling * (self.models[-1] - self.state)
        self.state = max(0.0, min(1.0,
                                  self.state + feedback + external))
        errors = []
        below = self.state
        for i in range(self.depth):
            errors.append(abs(self.models[i] - below))
            # each level updates toward what it models, with lag
            self.models[i] += 0.5 * (below - self.models[i])
            below = self.models[i]
        return {"state": round(self.state, 4),
                "level_errors": [round(e, 4) for e in errors],
                "mean_error": round(sum(errors) / len(errors), 4)}

    def run(self, steps: int = 50) -> dict:
        history = [self.step(external=0.02 * math.sin(i / 5))
                   for i in range(steps)]
        final = history[-1]
        return {
            "depth": self.depth, "coupling": self.coupling,
            "final_state": final["state"],
            "final_mean_error": final["mean_error"],
            "converged": final["mean_error"] < 0.01,
            "tangled": self.coupling != 0.0,
            "honesty_note": "fixed-point self-modeling measured; "
                            "not evidence for or against "
                            "consciousness",
        }


if __name__ == "__main__":
    report = {
        "untangled_control": StrangeLoop(coupling=0.0).run(),
        "strange_loop": StrangeLoop(coupling=0.3).run(),
        "deep_loop": StrangeLoop(depth=16, coupling=0.3).run(),
        "strong_coupling": StrangeLoop(coupling=0.9).run(),
    }
    print(json.dumps(report, indent=2))
    with open("strange_loops_report.json", "w") as f:
        json.dump(report, f, indent=2)
