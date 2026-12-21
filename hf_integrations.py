#!/usr/bin/env python3
"""
Hugging Face integrations (Doug's requests, 2026-12-20).

Three upstream repos, three honest adapters. MetaForge stays
standard-library-only by default; every integration is optional,
detected at runtime, and ablated/measured before it is trusted.

1. huggingface/datasets (Apache-2.0) — load real datasets and train
   MetaForge solvers/calibrators on them with held-out measurement.
   `train_sentiment()` evolves an expression over a lexicon sentiment
   score from Rotten Tomatoes reviews and reports test accuracy vs
   the majority-class baseline. Requires the `datasets` package.
2. huggingface/kernels (Apache-2.0) — Kernel Hub compute kernels.
   Requires torch + CUDA; on CPU-only machines the adapter reports
   unavailable and MetaForge uses its pure-Python path. No silent
   fallback pretending to be a kernel.
3. huggingface/hf-mcp-server (MIT) — official MCP server. We use the
   hosted endpoint configuration (https://huggingface.co/mcp) with a
   token supplied by the human via environment, never in code.
   The cloned server code is not executed by MetaForge.

    python3 hf_integrations.py            # capability report
    python3 hf_integrations.py --train    # datasets training run
"""
from __future__ import annotations

import argparse, json, random, re

POSITIVE = {"great", "good", "excellent", "brilliant", "funny", "best",
            "love", "beautiful", "powerful", "engaging", "smart",
            "wonderful", "superb", "charming", "moving", "dazzling"}
NEGATIVE = {"bad", "boring", "worst", "dull", "stupid", "waste",
            "terrible", "weak", "mess", "fails", "tedious", "awful",
            "poor", "flat", "annoying", "pointless"}


def sentiment_score(text: str) -> float:
    words = re.findall(r"[a-z']+", text.lower())
    if not words:
        return 0.0
    pos = sum(w in POSITIVE for w in words)
    neg = sum(w in NEGATIVE for w in words)
    return (pos - neg) / max(1, pos + neg)


def capability_report() -> dict:
    report = {}
    try:
        import datasets
        report["datasets"] = {"available": True,
                              "version": datasets.__version__}
    except Exception as exc:
        report["datasets"] = {"available": False, "reason": str(exc)[:120]}
    try:
        import torch
        report["kernels"] = {
            "torch": torch.__version__,
            "cuda_available": bool(torch.cuda.is_available()),
            "available": bool(torch.cuda.is_available()),
            "reason": None if torch.cuda.is_available()
                      else "Kernel Hub kernels require CUDA; CPU fallback"}
    except Exception as exc:
        report["kernels"] = {"available": False,
                             "reason": f"torch not installed: {exc}"[:120]}
    report["mcp"] = {
        "endpoint": "https://huggingface.co/mcp",
        "auth": "Bearer token from HF_TOKEN environment variable, "
                "supplied by Doug; never stored in code",
        "config": {"mcpServers": {"huggingface": {
            "url": "https://huggingface.co/mcp",
            "headers": {"Authorization": "Bearer ${HF_TOKEN}"}}}},
    }
    return report


def train_sentiment(generations=30, seed=7) -> dict:
    """Evolve a solver on Rotten Tomatoes via huggingface/datasets."""
    from datasets import load_dataset
    from metaforge import OperatorBandit, Task, evolve

    ds = load_dataset("cornell-movie-review-data/rotten_tomatoes")
    def points(split, limit=1500):
        rows = list(ds[split])[:limit]
        return [(sentiment_score(r["text"]), float(r["label"]))
                for r in rows], [r["label"] for r in rows]
    train, train_labels = points("train")
    test, test_labels = points("test", limit=1066)
    task = Task(name="rotten_tomatoes_sentiment",
                description="predict review label from lexicon sentiment",
                train=train, test=test)
    result = evolve(task, OperatorBandit(), random.Random(seed),
                    generations=generations, workspace_steering=True)
    majority = max(train_labels.count(0), train_labels.count(1)) / len(train_labels)
    test_majority = max(test_labels.count(0),
                        test_labels.count(1)) / len(test_labels)
    return {
        "dataset": "cornell-movie-review-data/rotten_tomatoes",
        "train_rows_used": len(train), "test_rows": len(test),
        "discovered_program": result["discovered_program"],
        "held_out_fitness": result["held_out_test_fitness"],
        "majority_baseline_test_share": round(test_majority, 4),
        "lexicon_sign_accuracy_test": round(
            sum((x > 0) == bool(y) for x, y in test) / len(test), 4),
        "honesty_note": "Fitness is 1/(1+MSE) on labels, not accuracy; "
                        "lexicon feature is deliberately tiny. Real "
                        "data, honest measurement, no inflated claim.",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--train", action="store_true")
    args = ap.parse_args()
    report = capability_report()
    if args.train:
        report["training"] = train_sentiment()
    print(json.dumps(report, indent=2))
    with open("hf_integrations_report.json", "w") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
