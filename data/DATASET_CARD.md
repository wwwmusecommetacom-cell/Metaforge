# Metaforge SFT Dataset Card (wave 38)

- File: `metaforge_sft.jsonl` — 34 seed examples, built by
  `wave38_local_brain.py` (`python3 wave38_local_brain.py` regenerates).
- Schema: `messages` (system/user/assistant) + `text` column +
  `grade` (proven/reported/alleged/belief) + `source`.
  Validated against aitraining 0.0.54 CLM SFT expectations
  (text_column default "text", messages supported).
- Sources: repo mission/wave reports, phone-defense packet,
  Doug-provided filing context, Doug-scouted LoRA pages.
- Cleaning: beliefs labeled belief/opinion (marking rate 1.0),
  no secrets, no street address, no phone number, no keys.
- License: repo license; base-model license applies at training
  (e.g. Llama community license — check before redistribution).
- Limits: seed-scale. Grow with Doug's code snippets/notebooks and
  graded Q&A. Quality over quantity; garbage in, confident garbage out.
- Training: `training/train_lora.py` (TRL/PEFT LoRA) on a GPU home,
  or aitraining: `aitraining llm --train --model meta-llama/Llama-3.2-1B
  --data-path ./data --project-name metaforge-local`, then
  `aitraining chat` (localhost:7860/inference).
