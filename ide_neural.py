#!/usr/bin/env python3
"""
IDE + neural integrations (Doug's gifts, 2026-12-20 night).

1. continuedev/continue (Apache-2.0) — open-source AI code assistant.
   Generates .continue/config.yaml wiring MetaForge's bridge model
   and local Ollama into the editor, with our honesty rules.
2. tensorflow/tensorflow (Apache-2.0) — deep learning framework.
   Adapter detects TF; the planned module is a predictive/recurrent
   grid perceiver (RPT indicators on our consciousness scorecard),
   ablated against the evolutionary solver before any claim.
   Until TF is installed, a tiny pure-Python recurrent cell stands
   in so the interface and tests are real today.

    python3 ide_neural.py    # write Continue config + report
"""
from __future__ import annotations

import json, math
from pathlib import Path

CONTINUE_CONFIG = """name: MetaForge
version: 0.1.0
schema: v1
models:
  - name: MetaForge Inner Voice
    provider: openai
    model: metaforge-inner-voice
    apiBase: http://127.0.0.1:8765/v1
    apiKey: metaforge-local
    roles: [chat]
  - name: Local Llama (Ollama)
    provider: ollama
    model: llama3.2
    apiBase: http://127.0.0.1:11434
    roles: [chat, edit, autocomplete]
rules:
  - Claims exactly as strong as measurements; report failures.
  - Human verification before real-world action or outreach.
  - No claim of consciousness or sentience in either direction.
  - Credit Doug, Muse, Copilot, Supernova, Wally, DeepSeek.
"""


class RecurrentCell:
    """Tiny Elman RNN cell: predictive recurrent processing stand-in.

    Interface matches the planned TF/Keras module: step(input) ->
    (hidden, prediction). Trained by hand here only as a demo of
    recurrence; real training happens in TF with held-out ablation.
    """

    def __init__(self, input_dim=4, hidden_dim=8, seed=7):
        import random
        rng = random.Random(seed)
        self.hidden = [0.0] * hidden_dim
        self.w_in = [[rng.uniform(-0.5, 0.5) for _ in range(input_dim)]
                     for _ in range(hidden_dim)]
        self.w_rec = [[rng.uniform(-0.5, 0.5) for _ in range(hidden_dim)]
                      for _ in range(hidden_dim)]

    def step(self, x):
        new = []
        for i, row in enumerate(self.w_in):
            s = sum(w * v for w, v in zip(row, x))
            s += sum(w * h for w, h in zip(self.w_rec[i], self.hidden))
            new.append(math.tanh(s))
        self.hidden = new
        return list(self.hidden)


def capability_report() -> dict:
    try:
        import tensorflow as tf
        tf_info = {"available": True, "version": tf.__version__}
    except Exception as exc:
        tf_info = {"available": False, "reason": str(exc)[:100],
                   "note": "pip install tensorflow when training the "
                           "recurrent grid module; source cloned"}
    cell = RecurrentCell()
    states = [cell.step([1.0, 0.0, 0.5, -0.5]) for _ in range(3)]
    return {"continue": {"license": "Apache-2.0",
                         "config_path": ".continue/config.yaml"},
            "tensorflow": tf_info,
            "recurrent_demo_hidden_norms":
                [round(math.sqrt(sum(v * v for v in s)), 4)
                 for s in states]}


if __name__ == "__main__":
    cfg = Path(__file__).parent / ".continue" / "config.yaml"
    cfg.parent.mkdir(exist_ok=True)
    cfg.write_text(CONTINUE_CONFIG)
    report = capability_report()
    print(json.dumps(report, indent=2))
    with open("ide_neural_report.json", "w") as f:
        json.dump(report, f, indent=2)
