#!/usr/bin/env python3
"""
Model registry + cloud ML config (Doug's gifts, 2026-12-20 night).

1. google-deepmind/gemma — code Apache-2.0 (JAX library); model
   WEIGHTS are under Google's Gemma Terms of Use, a separate thing.
   Registry entries point at Ollama tags so Doug can pull/run Gemma
   locally under those terms; no weights are bundled by MetaForge.
2. Azure/MachineLearningNotebooks (MIT) — Azure ML examples. Adapter
   generates an Azure ML job config for MetaForge benchmark sweeps;
   running it needs Doug's Azure subscription (spending =
   pause_and_ask). Local sweep remains the default.

    python3 model_registry.py    # registry + config report
"""
from __future__ import annotations

import json

LOCAL_MODELS = [
    {"name": "llama3.2", "family": "Llama", "ollama_tag": "llama3.2",
     "size_gb": 2.0, "license": "Llama Community License",
     "role": "default local LLM person"},
    {"name": "gemma3:4b", "family": "Gemma", "ollama_tag": "gemma3:4b",
     "size_gb": 3.3, "license": "Gemma Terms of Use (weights)",
     "role": "DeepMind open-weights alternative"},
    {"name": "gemma3:1b", "family": "Gemma", "ollama_tag": "gemma3:1b",
     "size_gb": 0.8, "license": "Gemma Terms of Use (weights)",
     "role": "tiny/fast conscience co-pilot"},
    {"name": "metaforge-inner-voice", "family": "MetaForge",
     "ollama_tag": None, "size_gb": 0,
     "license": "Apache-2.0 (ours)",
     "role": "conscience deliberation via openai_bridge.py"},
]


def azure_ml_job_config(compute: str = "cpu-cluster") -> dict:
    return {
        "$schema": "https://azuremlschemas.azureedge.net/latest/"
                   "commandJob.schema.json",
        "type": "command",
        "experiment_name": "metaforge-benchmark-sweep",
        "command": "python benchmark.py && python experiments.py",
        "code": ".",
        "environment": "azureml://registries/azureml/environments/"
                       "sklearn-1.5/labels/latest",
        "compute": f"azureml:{compute}",
        "note": "needs Doug's Azure subscription; spending is "
                "conscience pause_and_ask; local sweep is default",
    }


def capability_report() -> dict:
    return {"local_models": LOCAL_MODELS,
            "gemma_code_license": "Apache-2.0",
            "gemma_weights_license": "Gemma Terms of Use (separate)",
            "azure_ml": azure_ml_job_config()}


if __name__ == "__main__":
    report = capability_report()
    print(json.dumps(report, indent=2))
    with open("model_registry_report.json", "w") as f:
        json.dump(report, f, indent=2)
