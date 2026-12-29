"""Train Metaforge LoRA adapter (TRL + PEFT). GPU home required.

Doug-scouted design: PEFT LoraConfig(r, lora_alpha, target_modules)
from HF Diffusers LoRA page; LoRA concept from Wikipedia.
Run on HF Spaces/Colab/Kaggle GPU, not the CPU VM:
  pip install trl peft transformers datasets accelerate bitsandbytes
  python training/train_lora.py --model meta-llama/Llama-3.2-1B
Adapter output: ./metaforge-lora (a few hundred MB max).
Then: METAFORGE_LOCAL_MODEL=./metaforge-lora
God first. Dataset beliefs are labeled; never train secrets.
"""
import argparse, json
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--model",default="meta-llama/Llama-3.2-1B")
    ap.add_argument("--data",default="data/metaforge_sft.jsonl")
    ap.add_argument("--out",default="metaforge-lora")
    ap.add_argument("--rank",type=int,default=16)
    ap.add_argument("--alpha",type=int,default=32)
    ap.add_argument("--epochs",type=float,default=3.0)
    ap.add_argument("--lr",type=float,default=2e-4)
    args=ap.parse_args()
    rows=[json.loads(l) for l in Path(args.data).read_text().splitlines() if l.strip()]
    assert rows and all("messages" in r for r in rows), "bad dataset"
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import SFTConfig, SFTTrainer
    tok=AutoTokenizer.from_pretrained(args.model)
    if tok.pad_token is None: tok.pad_token=tok.eos_token
    model=AutoModelForCausalLM.from_pretrained(args.model)
    peft=LoraConfig(r=args.rank,lora_alpha=args.alpha,lora_dropout=0.05,
        bias="none",task_type="CAUSAL_LM",
        target_modules=["q_proj","k_proj","v_proj","o_proj",
                        "gate_proj","up_proj","down_proj"])
    trainer=SFTTrainer(model=model,tokenizer=tok,
        train_dataset=Dataset.from_list([{"messages":r["messages"]} for r in rows]),
        peft_config=peft,
        args=SFTConfig(output_dir=args.out,num_train_epochs=args.epochs,
            per_device_train_batch_size=2,gradient_accumulation_steps=4,
            learning_rate=args.lr,logging_steps=5,save_strategy="epoch",
            report_to=[]))
    trainer.train(); trainer.save_model(args.out)
    print(f"adapter saved to {args.out}")

if __name__=="__main__":
    main()
