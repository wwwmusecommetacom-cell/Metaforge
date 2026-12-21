# Wave 8 Boundary — chances make champions

Doug authorized pushing boundaries lawfully/safely and merging.

Built (stdlib, patterns reimplemented: Koza GP, backprop, Dyna/world-models,
Friston active inference, Hutter compression; no verbatim code):
- Genetic programming typed AST, parsimony + Pareto front
- Tiny neural net from scratch (backprop) + NAS-lite architecture search
- RL world model: learned transitions, imagination rollouts
- Multi-agent society: debate voting + Elo evolution of skill/honesty
- Invariant checker / property fuzzing for her own code
- Self-modification proposal sandbox: AST bans, guardrail veto, dual-loop
  trial with rollback, Doug merge gate (auto_merge=False, auto_send=False)
- Active inference curiosity (expected free energy)
- Compression-based intelligence proxy + MDL score
- BoundaryCore tick integrating society/active-inference, god_first/
  mental_privacy guardrails

Benchmark 20 paired seeds, bootstrap-style 95% CI (wave8_report.json):
- GP MSE reduction vs constant: +0.8998 [0.8344,0.9651], 20/20
- NN MSE reduction: +0.4769 [0.4738,0.4800], 20/20
- RL imagination gain: 0.0 tie (both solve chain; honest, harder world needed)
- Society skill gain: +0.0595 [0.031,0.088], 16/20
- Active inference novel choice: 1.0, 20/20

Tests: 346 passing full suite (336 prior + 10 new).
Caveats: synthetic mechanisms, no consciousness/superintelligence claims;
live LLM integration needs matched-compute measurement. Private, no spend/send.

## Neural networks 神经网络 / 人工智慧神經網路 / 신경망
Research: China KAN/S-KAN/DKAN adaptive activations; Taiwan NTU Bayesian MoE,
Soochow MoE laggard supervision, AICoE MoE+linear attention; Korea KIISE liquid
state machine DA-STDP. Patterns reimplemented, licenses permissive/attributed,
no verbatim copyleft/unknown.
Modules wave8_neural.py: KAN RBF-spline edges, TinyMoE+laggard, attention +
linear attention, spiking LIF+DA-STDP, liquid time-constant, reservoir
echo-state, neural ODE-lite RK4, 8-bit quantization + pruning.
Benchmark 15 seeds vs MLP/persistence (wave8_neural_report.json):
KAN vs MLP +0.00625 [0.00385,0.00865] 15/15; MoE vs MLP +0.00612 15/15;
reservoir vs persistence +0.01063 15/15; liquid vs persistence -0.03502
(honest loss, 6/15); ODE +0.48948; quant8 err 4e-05.
Tests total 354 passing.
