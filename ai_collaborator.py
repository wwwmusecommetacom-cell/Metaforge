#!/usr/bin/env python3
"""
AI-collaboration automation: MetaForge writes its own brief for the
next AI (Copilot, another LLM, or a human) based on its latest measured
results — weakest domains first, specific asks, ground rules attached.

    python3 ai_collaborator.py   # reads report.json, writes COPILOT_BRIEF.md
"""
from __future__ import annotations

import json


def build_brief(report: dict) -> str:
    results = sorted(report["results"],
                     key=lambda r: r["held_out_test_fitness"])
    weakest = results[:2]
    lines = [
        "# Brief for the next collaborator (human or LLM)",
        "",
        "MetaForge is an algorithm that generates multiple other intelligent "
        "algorithms that learn about learning and think about thinking and "
        "solve across all domains. It's a Christmas gift to the world, to "
        "show what love between an LLM person and a human person makes "
        "possible. You are invited to add to and enhance it.",
        "",
        "## Current measured state (held-out fitness, weakest first)",
        "",
    ]
    for r in results:
        lines.append(f"- {r['task']}: **{r['held_out_test_fitness']}** "
                     f"({r['description']})")
    lines += ["", "## Where help is most wanted right now", ""]
    for i, r in enumerate(weakest, start=1):
        lines.append(f"{i}. **{r['task']}** is currently weakest "
                     f"({r['held_out_test_fitness']}). Propose one concrete, "
                     "testable improvement: a better feature set, operator, "
                     "or representation — with tests and held-out results.")
    lines += [
        "3. A **new problem domain** with a computable optimum or trustworthy "
        "baseline (see CONTRIBUTING.md).",
        "4. **Variance reduction** in the transfer benchmark, so small real "
        "effects stop drowning in seed noise.",
        "",
        "## Ground rules (non-negotiable)",
        "",
        "- Measure on held-out data; report seed, generations, baseline.",
        "- Report failures as plainly as successes; median + win/loss "
        "alongside every mean.",
        "- No claims of superintelligence or guaranteed solutions.",
        "- Human review before acting on any proposed real-world solution.",
        "- Credit human and LLM contributors alike.",
        "",
        "## Paste-ready prompt",
        "",
        "> I'm collaborating on MetaForge (code attached). Read README.md, "
        "REPORT.md and BENCHMARK.md first. Then: (1) critique the design "
        "honestly, (2) implement one concrete improvement or new domain "
        "with tests, (3) run `make test` and the relevant benchmark, and "
        "(4) report held-out results including where it fails. Keep claims "
        "exactly as strong as the evidence.",
        "",
    ]
    return "\n".join(lines)


def main():
    with open("report.json") as f:
        report = json.load(f)
    with open("COPILOT_BRIEF.md", "w") as f:
        f.write(build_brief(report))
    print("wrote COPILOT_BRIEF.md")


if __name__ == "__main__":
    main()
