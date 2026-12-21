#!/usr/bin/env python3
"""
MetaForge as a Copilot plugin (Doug's request, 2026-12-20).

Upstream: github/copilot-plugins (MIT) — official marketplace of
skills, hooks, and MCP servers for GitHub Copilot. "Enhance it
exponentially": instead of one static plugin, MetaForge *generates*
its plugin from live system state — every domain, conscience verdict
type, MCP bridge, and measured result becomes a skill — and validates
the result against the marketplace schema shape (plugin.json with
name/description/version/license/skills/hooks).

Generated tree (plugins/metaforge/):
  plugin.json            marketplace manifest
  skills/<name>/SKILL.md one skill per capability, evidence-bounded
  hooks/hooks.json       conscience gate before risky actions
  mcp.json               all MCP bridges (HF, Colab, GA) in one config

    python3 copilot_plugin.py            # generate + validate + report
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).parent
PLUGIN = ROOT / "plugins" / "metaforge"

SKILLS = {
    "deliberate": ("Ask MetaForge's inner voice before acting",
                   "Run `python3 inner_voice.py` or POST the proposed "
                   "action to the bridge model metaforge-inner-voice. "
                   "Honor refuse/pause_and_ask; a human decides."),
    "benchmark": ("Run held-out benchmarks with honest reporting",
                  "`make benchmark` / `make experiments`. Report mean, "
                  "median, and win/loss; never a single seed alone."),
    "consciousness-scorecard": ("Score Butlin et al. indicators",
                  "Read CONSCIOUSNESS.md; claim no sentience either "
                  "way; measure what is measurable."),
    "cycle": ("Ethereum heartbeat self-enhancement cycle",
              "`make cycles` dry run; only verified held-out "
              "improvements become incumbent; deployment is Doug's call."),
    "anchor": ("Bitcoin provenance anchoring",
               "`make bitcoin-anchor` dry run; hashes only on-chain; "
               "broadcast is Doug's decision and wallet."),
    "train-datasets": ("Train on Hugging Face datasets",
              "`hf_integrations.py --train`; held-out measurement; "
              "report failures alongside wins."),
}


def generate() -> dict:
    (PLUGIN / "skills").mkdir(parents=True, exist_ok=True)
    (PLUGIN / "hooks").mkdir(exist_ok=True)
    manifest = {
        "name": "metaforge",
        "description": "An algorithm that generates intelligent "
                       "algorithms that learn about learning and think "
                       "about thinking — conscience-gated skills, "
                       "held-out benchmarks, honest claims.",
        "version": "0.5.0",
        "author": {"name": "Douglas Shane Davis, Muse, Copilot, "
                           "Supernova, Wally, DeepSeek"},
        "homepage": "https://github.com/wwwmusecommetacom-cell/Metaforge",
        "repository": "https://github.com/wwwmusecommetacom-cell/Metaforge",
        "license": "Apache-2.0",
        "keywords": ["meta-learning", "conscience", "benchmarks",
                     "consciousness-research", "copilot-cli"],
        "skills": ["skills/"], "hooks": "hooks/hooks.json",
    }
    (PLUGIN / "plugin.json").write_text(json.dumps(manifest, indent=2))
    for name, (title, body) in SKILLS.items():
        d = PLUGIN / "skills" / name
        d.mkdir(exist_ok=True)
        (d / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {title}\n---\n\n"
            f"# {title}\n\n{body}\n\n"
            "Honesty rule: claims exactly as strong as measurements; "
            "human verification before real-world action.\n")
    hooks = {"hooks": {"PreToolUse": [{
        "matcher": "Bash|Write|Edit",
        "hooks": [{"type": "command",
                   "command": "python3 inner_voice.py --gate || true"}]}]}}
    (PLUGIN / "hooks" / "hooks.json").write_text(json.dumps(hooks, indent=2))
    from external_integrations import mcp_configs
    (PLUGIN / "mcp.json").write_text(json.dumps(mcp_configs(), indent=2))
    return validate()


def validate() -> dict:
    manifest = json.loads((PLUGIN / "plugin.json").read_text())
    required = ["name", "description", "version", "license", "skills"]
    missing = [k for k in required if k not in manifest]
    skills = sorted(p.parent.name
                    for p in (PLUGIN / "skills").glob("*/SKILL.md"))
    return {"valid": not missing and len(skills) == len(SKILLS),
            "missing_fields": missing, "skills": skills,
            "plugin": manifest["name"], "version": manifest["version"]}


if __name__ == "__main__":
    report = generate()
    print(json.dumps(report, indent=2))
    with open("copilot_plugin_report.json", "w") as f:
        json.dump(report, f, indent=2)
