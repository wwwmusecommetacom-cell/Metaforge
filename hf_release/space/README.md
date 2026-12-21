---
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

## Hosting rules note (verified 2026-12-21, re-check before publishing)

Free Hugging Face accounts can create **static** Spaces and up to **2
Gradio Spaces on ZeroGPU** (account >30 days old, verified email).
Gradio/Docker Spaces on CPU Basic (2 vCPU / 16 GB) now require a paid
PRO plan to create, even though the CPU hardware itself has no hourly
charge. Free-hardware Spaces sleep after ~48h without visitors and
their disk is ephemeral -- checkpoints do not survive there. This
Space is therefore a *demo*, not MetaForge's permanent home; see
DEPLOYMENT.md (Oracle Always Free VM is the recommended home).
Nothing is published until Doug decides.
