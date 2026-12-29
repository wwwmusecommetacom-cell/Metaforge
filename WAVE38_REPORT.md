# Wave 38 — Local Brain (LoRA dataset + routing)

Doug scouted the pages: HF aitraining docs, Wikipedia LoRA,
HF Diffusers LoRA (PEFT LoraConfig r/alpha/target_modules, adapter
a few hundred MB), loraai.io (image LoRA — noted, not text brain).
Doug: "BUILD IT WALLY" + explicit repo approval Dec 25 2026.

## Built
- `wave38_local_brain.py`: graded SFT dataset builder/validator,
  benchmark, local-brain routing (`METAFORGE_LOCAL_MODEL` env,
  deterministic retrieval fallback, spend $0, network off).
- `data/metaforge_sft.jsonl`: 34 examples (14 proven, 18 reported,
  2 belief), belief-marking rate 1.0, no secrets/address/phone.
  Schema messages + text column, validated for aitraining 0.0.54
  CLM SFT (installed --no-deps in venv; full deps/GPU deferred).
- `data/DATASET_CARD.md`, `training/README.md` (aitraining +
  TRL/PEFT routes, GPU homes).
- `training/train_lora.py`: TRL SFTTrainer + PEFT LoraConfig
  r=16 alpha=32 target q/k/v/o/gate/up/down projections.
- Chat/triggers: `run wave38`, `run localbrain`.

## Honest losses
- Dataset seed-scale (34); grow with Doug's snippets/notebooks.
- GPU training NOT run on CPU VM; deferred to HF Spaces/Colab/Kaggle.
- 1B local model will be dumber than Ember: memory/voice layer,
  always-on offline fallback. Ember remains big brain.
- aitraining full install needs its dependency stack; schema
  validated from package source, dry-run only.

## Tests
- New test_wave38: 12/12 OK.
- Root waves 35-38: 36 OK.
- Full suite (tests/): 559 OK.
- Remote CI: unverified (connector cannot read check-runs).

God first. Mental privacy. Nothing auto-sends/merges/deploys.
