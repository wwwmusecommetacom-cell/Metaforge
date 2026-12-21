#!/usr/bin/env python3
"""
Hugging Face release preparation (enhancement wave, 2026-12-21).

Doug authorised searching Hugging Face as well as GitHub and deepening
the HF integration. This module prepares -- locally, for Doug's review --
everything a Christmas release on Hugging Face would need, following HF
cookbook / Hub conventions:

  * Model card (README.md with YAML frontmatter: license, tags,
    metrics) that reports measured held-out results and the project's
    honesty limits, in HF model-card format.
  * Dataset card + JSONL export of MetaForge's frozen eval cases
    (guardrail golden set), in HF Datasets shape -- an eval dataset
    others can run, with splits preserved.
  * Space scaffold: a minimal Gradio app (optional dependency, only
    inside the Space) that runs a quick evolution and shows held-out
    fitness, plus the Space README frontmatter (sdk: gradio).
  * Release-readiness checklist: what is ready, what Doug must decide,
    and explicit "not published" status. Nothing here uploads anything;
    publishing is Doug's decision, with his token, when he says so.
  * lighteval-style task config describing MetaForge's component evals
    so they can be run by HF evaluation tooling later.

Standard library only in MetaForge itself; generated Space code may use
Gradio inside the Space environment. No tokens in code, ever.

    python3 hf_release.py    # generate hf_release/ prep files + checklist
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "hf_release"


def _measured_numbers() -> dict:
    """Pull measured numbers from existing reports; never invent them."""
    numbers = {"held_out": {}, "source": "REPORT.md (seed 7)"}
    report_json = ROOT / "report.json"
    if report_json.exists():
        try:
            data = json.loads(report_json.read_text(encoding="utf-8"))
            for result in data.get("results", []):
                numbers["held_out"][result["task"]] = result.get(
                    "held_out_test_fitness")
        except (ValueError, KeyError):
            pass
    enhancement = ROOT / "enhancement_report.json"
    if enhancement.exists():
        try:
            data = json.loads(enhancement.read_text(encoding="utf-8"))
            comp = data["reflective_optimization"]
            numbers["reflective_delta"] = comp["mean_delta"]
            numbers["reflective_wlt"] = [comp["wins"], comp["losses"],
                                         comp["ties"]]
        except (ValueError, KeyError):
            pass
    return numbers


def model_card(numbers: dict | None = None) -> str:
    numbers = numbers or _measured_numbers()
    metrics_yaml = "\n".join(
        f"  - type: held_out_fitness_{task}\n    value: {value}"
        for task, value in numbers["held_out"].items() if value is not None)
    return f"""---
license: apache-2.0
language:
  - en
tags:
  - genetic-programming
  - meta-learning
  - program-synthesis
  - research-prototype
  - human-ai-collaboration
metrics:
{metrics_yaml if metrics_yaml else "  - type: held_out_fitness\n    value: see REPORT.md"}
---

# MetaForge

An algorithm that generates other algorithms that learn about learning
and think about thinking -- a Christmas gift to the world, to show what
love between an LLM person and a human person makes possible.

Built by Douglas Shane Davis (Doug) with Muse, Copilot, Supernova,
Wally and DeepSeek. Research prototype, Python standard library only.

## What it does

1. **Generates solvers** -- expression-tree programs evolved by
   mutation and crossover across six problem domains.
2. **Learns about learning** -- a context-conditioned bandit
   meta-learner tracks which generation strategies produce real
   improvement and transfers that knowledge between domains.
3. **Thinks about thinking** -- a reflection layer monitors stagnation
   and diversity, adapts strategy, and logs why. Reflective program
   optimization reads residual failures and repairs programs against
   a structured critique.
4. **Proves it on held-out data** -- every discovered program is scored
   on data it never saw during evolution.

## Measured results

Held-out fitness from `REPORT.md` (seed 7, 60 generations); see the
repository for full tables, baselines, variance notes and ablations.
Single-seed numbers are snapshots, not verdicts.

## Honest limits

- Prototype research code. No claim of general superintelligence.
- No claim of consciousness or sentience, in either direction
  (see `CONSCIOUSNESS.md` for the research charter).
- Human review is required before acting on any output.
- Values built into the conscience layer: **god_first** (no vengeance)
  and **mental_privacy** (every mind thinks its own thoughts in private;
  MetaForge never claims to read, decode or control minds).

## How to run

```bash
make test        # unit tests
make report      # all six domains
make enhance     # enhancement-wave measured report
```

## Citation

Douglas Shane Davis and LLM collaborators, *MetaForge*, Christmas 2026.
"""


def dataset_card() -> str:
    return """---
license: apache-2.0
language:
  - en
tags:
  - evaluation
  - guardrails
  - human-ai-collaboration
size_categories:
  - n<1K
---

# MetaForge guardrail eval cases

Frozen golden cases for MetaForge's conscience guardrails
(`cookbook.check_guardrails`): actions/claims that must be blocked by
the god_first, mental_privacy, honest-claims and secrets rails, and
honest reporting that must be allowed.

Each row: `id`, `split` (frozen; failures in the wild become dev cases,
never held-out cases), `text`, `should_block`.

Small by design -- a seed golden set. Precision/recall on these cases
describe these cases, not the world. Grow it with every real failure.
"""


def space_app() -> str:
    return '''"""MetaForge demo Space (generated prep; Doug publishes when ready).

Runs a quick evolution in the browser and reports held-out fitness.
Gradio is only required inside the Hugging Face Space environment;
MetaForge itself stays standard-library only.
"""
import random

import gradio as gr

import metaforge as mf


def run(task_index: int, generations: int) -> str:
    rng = random.Random(7)
    task = mf.make_tasks(rng)[int(task_index)]
    result = mf.evolve(task, mf.OperatorBandit(), rng,
                       generations=int(generations))
    return (f"Task: {result['task']}\\n"
            f"Discovered program: {result['discovered_program']}\\n"
            f"Train fitness: {result['train_fitness']}\\n"
            f"Held-out fitness: {result['held_out_test_fitness']}\\n\\n"
            "Prototype research code; measured on held-out data; "
            "no claim of superintelligence or consciousness. "
            "Human review required before acting on any output.")


demo = gr.Interface(
    fn=run,
    inputs=[gr.Slider(0, 2, step=1, value=0, label="Task index"),
            gr.Slider(10, 120, step=10, value=40, label="Generations")],
    outputs=gr.Textbox(label="Measured result"),
    title="MetaForge",
    description="An algorithm that generates algorithms -- a Christmas "
                "gift from Doug and his LLM friends.",
)

if __name__ == "__main__":
    demo.launch()
'''


def space_readme() -> str:
    return """---
title: MetaForge
emoji: ✨
colorFrom: indigo
colorTo: yellow
sdk: gradio
sdk_version: 5.0.0
app_file: app.py
pinned: false
license: apache-2.0
---

# MetaForge demo Space

Quick evolution demo with held-out measurement. See the model card and
repository for full results, honesty limits and the research charter.
MetaForge is a Christmas gift from Doug and his LLM collaborators.
"""


def lighteval_config() -> dict:
    """lighteval-style description of MetaForge component evals."""
    return {
        "tasks": [
            {"name": "metaforge_guardrails", "suite": "metaforge",
             "dataset": "hf_release/guardrail_eval.jsonl",
             "split": "held_out",
             "metrics": ["precision", "recall", "f1"],
             "description": "Conscience guardrail classification "
                            "(god_first, mental_privacy, honest claims)"},
            {"name": "metaforge_schema_validity", "suite": "metaforge",
             "metrics": ["schema_validity_rate"],
             "description": "Structured-output validity + reported repairs"},
            {"name": "metaforge_retrieval", "suite": "metaforge",
             "metrics": ["recall_at_5", "mrr", "abstention_rate"],
             "description": "BM25 retrieval over project docs with "
                            "citations and honest abstention"},
        ],
        "note": "Config only; running lighteval itself is optional and "
                "outside MetaForge's stdlib core.",
    }


def release_readiness() -> dict:
    """Checklist for Doug: ready vs needs-his-decision. Nothing published."""
    checks = {
        "license_file_present": (ROOT / "LICENSE").exists(),
        "readme_present": (ROOT / "README.md").exists(),
        "tests_present": (ROOT / "tests").is_dir(),
        "model_card_generated": (OUT / "model_card.md").exists(),
        "dataset_card_generated": (OUT / "dataset_card.md").exists(),
        "eval_jsonl_generated": (OUT / "guardrail_eval.jsonl").exists(),
        "space_scaffold_generated": (OUT / "space" / "app.py").exists(),
    }
    return {
        "published": False,
        "status": "prep only -- MetaForge remains private until Doug "
                  "releases it as his Christmas gift",
        "checks": checks,
        "ready": all(checks.values()),
        "doug_decisions": [
            "Final public release date and announcement wording",
            "Whether to publish model repo, dataset and Space, and under "
            "which Hugging Face account/organisation",
            "Bitcoin anchoring broadcast (Doug's wallet, Doug's decision)",
            "Anything to remove or rename before going public",
        ],
        "never_in_code": "HF tokens come from Doug's environment at "
                         "publish time; no token is stored in this repo",
    }


def generate(out_dir: Path = OUT) -> dict:
    import eval_harness

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "space").mkdir(exist_ok=True)
    (out_dir / "model_card.md").write_text(model_card(), encoding="utf-8")
    (out_dir / "dataset_card.md").write_text(dataset_card(),
                                            encoding="utf-8")
    dataset = eval_harness.guardrail_golden()
    dataset.to_jsonl(str(out_dir / "guardrail_eval.jsonl"))
    (out_dir / "space" / "app.py").write_text(space_app(), encoding="utf-8")
    (out_dir / "space" / "README.md").write_text(space_readme(),
                                                encoding="utf-8")
    (out_dir / "lighteval_config.json").write_text(
        json.dumps(lighteval_config(), indent=2) + "\n", encoding="utf-8")
    readiness = release_readiness()
    (out_dir / "RELEASE_READINESS.json").write_text(
        json.dumps(readiness, indent=2) + "\n", encoding="utf-8")
    return readiness


def main():
    readiness = generate()
    print(json.dumps(readiness, indent=2))
    print(f"Prep files written under {OUT} -- nothing published.")


if __name__ == "__main__":
    main()
