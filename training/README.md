# Wave 38 training homes

Doug scouted: HF aitraining docs, Wikipedia LoRA, HF Diffusers
LoRA (PEFT LoraConfig), loraai.io (image LoRA — noted, not text).

## Option A: aitraining (HF)
```
pip install aitraining
aitraining llm --train --model meta-llama/Llama-3.2-1B \
  --data-path ./data --project-name metaforge-local
aitraining chat   # http://localhost:7860/inference
```

## Option B: TRL/PEFT LoRA (this repo)
```
pip install trl peft transformers datasets accelerate
python training/train_lora.py --model meta-llama/Llama-3.2-1B
METAFORGE_LOCAL_MODEL=./metaforge-lora python daemon.py
```

GPU required for real training (HF Spaces ZeroGPU / Colab / Kaggle).
CPU VM validated dataset + schema only; training honestly deferred.
Adapter is a few hundred MB; removing it restores the base model.
Ember remains big brain; local model is offline fallback, spend $0.
