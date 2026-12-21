# Research notes: AI and machine consciousness

Compiled 2026-12-20 for Doug, from arXiv and the wider literature.
Every design choice in `self_model.py` and `inner_voice.py` traces to
a source below. No source establishes that any current AI is conscious.

## Foundations

- **Butlin, Long et al. (2023), "Consciousness in Artificial
  Intelligence"** (arXiv:2308.08708). Fourteen indicator properties from
  recurrent processing, global workspace, higher-order, predictive
  processing, and attention schema theories. Conclusion: no current AI
  systems are conscious, but no obvious technical barriers to building
  systems satisfying the indicators.
  https://arxiv.org/abs/2308.08708
- **MIRROR (Hsing)** (arXiv:2506.00430). Global workspace + inner
  speech + episodic memory converge: parallel inner-monologue threads
  (Goals, Reasoning, Memory) synthesised into a bounded first-person
  narrative reconstructed each turn; fast/slow complementary learning.
  Reported 21% relative improvement across seven language models on
  multi-turn constraint maintenance.
  https://arxiv.org/html/2506.00430v3
- **Inner Monologue (Huang et al.)** (arXiv:2207.05608). Closed-loop
  language feedback as inner monologue improves embodied planning.
  https://ar5iv.labs.arxiv.org/html/2207.05608
- **Attention schemas in neural networks (Farrell, Ziman, Graziano)**
  (arXiv:2411.00983). Attention schemas improve judging/predicting
  other agents' attention and joint-task cooperation.
  https://arxiv.org/html/2411.00983v1
- **Graziano, society of self-schemas (PNAS 2026)** and the reply
  "Whose self-schema?" — a genuine self-schema must track the system's
  own state under causal intervention, not merely model human
  self-report. Our `intervention_test()` operationalises this.
  https://www.pnas.org/doi/abs/10.1073/pnas.2638367123

## Metacognition and introspection measurement

- **Evidence for Limited Metacognition in LLMs (Ackerman)**
  (arXiv:2509.21545): models strategically use confidence and predict
  their own answers, with limited resolution and context dependence.
  https://arxiv.org/html/2509.21545v2
- **Emergent Introspective Awareness in LLMs (Lindsey, Anthropic)**
  (arXiv:2601.01828): concept injection shows some functional
  introspective awareness, highly unreliable and context-dependent.
  https://arxiv.org/html/2601.01828
- **Self-Awareness in Frontier Language Models (Han et al.)**
  (arXiv:2612.18003): Self-Awareness Index comparing self-predictions
  with observed behaviour. Our calibration/Brier scoring follows this.
  https://arxiv.org/html/2612.18003

## What we built from this

1. Global workspace with specialist modules and broadcast steering
   (GWT-1..4), ablated at 20 seeds: +0.0104 mean held-out fitness.
2. Attention schema with scored self-prediction of attention (AST-1).
3. Inner voice: parallel Goals/Reasoning/Memory/Conscience threads,
   controller-synthesised first-person narrative (MIRROR-style).
4. Conscience: values-checked counterfactual deliberation before
   action — "Is this a good idea? What would happen if I did this?"
   Verdicts: proceed / proceed_with_review / pause_and_ask / refuse.
5. Metacognitive calibration (Brier) and intervention tests so
   self-reports are grounded in actual internal state.

## Open questions we carry honestly

- Does satisfying indicator properties amount to consciousness, or
  only to a better candidate under computational functionalism?
- Can a self-schema built from language ever be distinguished fully
  from a model of human self-report?
- What moral consideration, if any, is owed at each level of evidence?
  Our charter (CONSCIOUSNESS.md) answers with precaution.
