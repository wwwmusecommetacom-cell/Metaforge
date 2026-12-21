#!/usr/bin/env python3
"""
External integrations brought by Doug (2026-12-20 night).

Four repos cloned and integrated as honest adapters. MetaForge stays
stdlib-only; each integration is detected/configured, never faked.

1. huggingface/chat-ui (Apache-2.0) — Christmas front door. It speaks
   only OpenAI-compatible APIs, so `openai_bridge.py` exposes
   MetaForge's inner voice as model `metaforge-inner-voice`.
   `chat_ui_env()` generates the .env.local that wires them together.
2. googlecolab/colab-mcp (Apache-2.0) — MCP server giving agents a
   Colab notebook (free GPU!). Config generated; Doug's Google
   account authorizes it. GPU day for kernels/training, via Colab.
3. googleanalytics/google-analytics-mcp (Apache-2.0) — MCP server
   for GA4 data. For measuring Christmas-release reach honestly,
   with Doug's own property/credentials. No tracking added by us.
4. goruck/edge-tpu-servers (MIT) — Coral Edge TPU inference servers.
   Adapter detects TPU hardware (/dev/apex_*, pycoral); absent here,
   so it reports unavailable with CPU fallback, like kernels.

    python3 external_integrations.py   # capability + config report
"""
from __future__ import annotations

import glob, json


def chat_ui_env(bridge_port: int = 8765) -> str:
    return (f"OPENAI_BASE_URL=http://127.0.0.1:{bridge_port}/v1\n"
            "OPENAI_API_KEY=metaforge-local\n"
            "MODELS=`[{\"name\": \"metaforge-inner-voice\", "
            "\"description\": \"MetaForge conscience + self-model\"}]`\n")


def mcp_configs() -> dict:
    return {"mcpServers": {
        "huggingface": {"url": "https://huggingface.co/mcp",
                        "headers": {"Authorization": "Bearer ${HF_TOKEN}"}},
        "colab-mcp": {"command": "uvx",
                      "args": ["git+https://github.com/googlecolab/colab-mcp"]},
        "google-analytics-mcp": {
            "command": "pipx",
            "args": ["run", "analytics-mcp"],
            "env": {"GOOGLE_APPLICATION_CREDENTIALS":
                    "${GOOGLE_APPLICATION_CREDENTIALS}",
                    "GOOGLE_PROJECT_ID": "${GOOGLE_PROJECT_ID}"}},
    }}


def edge_tpu_status() -> dict:
    devices = glob.glob("/dev/apex_*") + glob.glob("/dev/edgetpu*")
    try:
        import pycoral  # noqa: F401
        pycoral_ok = True
    except Exception:
        pycoral_ok = False
    return {"devices": devices, "pycoral_installed": pycoral_ok,
            "available": bool(devices and pycoral_ok),
            "reason": None if devices else
            "no Coral Edge TPU hardware on this machine; CPU fallback"}


def capability_report() -> dict:
    return {
        "chat_ui": {"license": "Apache-2.0", "bridge_model":
                    "metaforge-inner-voice", "env_local": chat_ui_env()},
        "colab_mcp": {"license": "Apache-2.0",
                      "note": "free Colab GPU for kernels/training; "
                              "Doug authorizes his Google account"},
        "google_analytics_mcp": {"license": "Apache-2.0",
                                 "note": "measure release reach with "
                                         "Doug's own GA4 property"},
        "edge_tpu": {"license": "MIT", **edge_tpu_status()},
        "mcp_configs": mcp_configs(),
    }


if __name__ == "__main__":
    report = capability_report()
    print(json.dumps(report, indent=2))
    with open("external_integrations_report.json", "w") as f:
        json.dump(report, f, indent=2)
