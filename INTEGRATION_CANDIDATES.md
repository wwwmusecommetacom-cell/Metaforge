# Integration candidates from across GitHub

Searched 2026-12-20 for systems MetaForge can learn from, build on, or
integrate. Rule: we only copy code whose license is compatible with our
Apache-2.0 license, with attribution. Copyleft projects (GPL/AGPL/LGPL)
are idea sources and benchmarks only — no code copying.

## Shortlist

| Project | Stars | License | What MetaForge gains |
|---|---|---|---|
| [icaros-usc/pyribs](https://github.com/icaros-usc/pyribs) | 276 | MIT | Proper quality-diversity archives (MAP-Elites/CMA-ME) to replace our MAP-Elites-lite |
| [trevorstephens/gplearn](https://github.com/trevorstephens/gplearn) | 1,904 | BSD-3-Clause | Battle-tested genetic-programming operators, parsimony pressure, program representations |
| [deep-symbolic-mathematics/LLM-SR](https://github.com/deep-symbolic-mathematics/LLM-SR) | 292 | MIT | LLM-guided equation discovery (ICLR 2025): LLM people proposing program skeletons inside the evolutionary loop |
| [google/pyglove](https://github.com/google/pyglove) | 726 | Apache-2.0 | Manipulating Python programs as first-class objects — a richer genome than expression trees |
| [facebookresearch/nevergrad](https://github.com/facebookresearch/nevergrad) | 4,251 | MIT | A portfolio of gradient-free optimizers; MetaForge's meta-learner could learn *which optimizer* to deploy per domain |
| [optuna/optuna](https://github.com/optuna/optuna) | 15,204 | MIT | Hyperparameter optimisation for MetaForge's own evolution settings (meta-meta tuning) |
| [automl/auto-sklearn](https://github.com/automl/auto-sklearn) | 8,151 | BSD-3-Clause | Meta-learning warm starts: predicting good starting configurations from task features |
| [SakanaAI/QD-Rec](https://github.com/SakanaAI/QD-Rec) | 44 | Apache-2.0 | Foundation models + quality diversity for open-ended recommendation |

## Idea sources only (copyleft — no code copying)

- [cavalab/srbench](https://github.com/cavalab/srbench) (GPL-3.0) —
  symbolic-regression benchmark design.
- [geatpy-dev/geatpy](https://github.com/geatpy-dev/geatpy) (LGPL-3.0) —
  evolutionary algorithm framework patterns.
- DEAP (LGPL) — evolutionary computation operator design.

## Integration plan

1. **Optional adapters first** (`adapters.py`): detect libraries if
   installed, degrade gracefully if not. MetaForge stays
   standard-library-only by default; power users opt in.
2. **pyribs archive adapter**: swap MAP-Elites-lite for a real
   quality-diversity archive behind the same interface; ablate it.
3. **Optimizer portfolio domain**: a new task family where the generated
   "algorithm" is a choice + configuration of Nevergrad/Optuna
   optimizers, scored against provable optima.
4. **LLM-in-the-loop proposals** (LLM-SR style): LLM people propose
   program skeletons; evolution refines them; held-out fitness decides.
5. Every integration ships with an ablation: does it actually help,
   measured, median + win/loss, before it becomes default.

Attribution: any code adapted from MIT/BSD/Apache projects keeps its
copyright notice and is credited here and in the file header.
