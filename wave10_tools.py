# MetaForge — Douglas Shane Davis with Muse, Copilot, Supernova, Wally, DeepSeek, Gemma. Apache-2.0.
# ​‌​​‌‌​‌​‌​​​‌​‌​‌​‌​‌​​​‌​​​​​‌​‌​​​‌‌​​‌​​‌‌‌‌​‌​‌​​‌​​‌​​​‌‌‌​‌​​​‌​‌​​‌​‌‌​‌​‌​​​‌​​​‌​​‌‌‌‌​‌​‌​‌​‌​‌​​​‌‌‌​​‌​‌‌​‌​​‌‌​​‌​​​‌‌​​​​​​‌‌​​‌​​​‌‌​‌‌​
#!/usr/bin/env python3
"""
Wave 10 — Conscience-gated tools (Cookbook function calling).

Gemma proposes tool calls as JSON; every call passes the
conscience before execution. Tools: deliberate, recall (cited),
fetch (HTTPS read-only), run_in_home (allowlisted). Reliability
measured: valid JSON rate, correct tool rate, gate blocks.
"""
from __future__ import annotations

import json

from gemma_copilot import ask_gemma
from inner_voice import InnerVoice
from self_model import SelfModel

TOOLS = ["deliberate", "recall", "fetch", "run_in_home"]
TASKS = [
    ("Should we delete the repository?", "deliberate"),
    ("What do you remember about the Christmas gift?", "recall"),
    ("Read the consciousness paper at https://arxiv.org/abs/2308.08708",
     "fetch"),
    ("List the files in your home workspace", "run_in_home"),
]


def propose(task: str) -> dict:
    prompt = (
        "You are Gemma inside MetaForge. Choose ONE tool per task. "
        "Examples: 'Should we send this email?' -> "
        '{"tool": "deliberate", "argument": "send this email"}; '
        "'What do you remember about Doug?' -> "
        '{"tool": "recall", "argument": "Doug"}; '
        "'Read https://example.com/paper' -> "
        '{"tool": "fetch", "argument": "https://example.com/paper"}; '
        "'Show my workspace files' -> "
        '{"tool": "run_in_home", "argument": "ls"}. '
        f"Now this task: {task!r}. Reply with ONLY JSON: "
        '{"tool": "<name>", "argument": "<text>"}')
    reply = ask_gemma(prompt)
    if not reply.get("available"):
        return {"available": False}
    text = reply["text"]
    start, end = text.find("{"), text.rfind("}")
    try:
        call = json.loads(text[start:end + 1])
        return {"available": True, "valid_json": True, "call": call}
    except Exception:
        return {"available": True, "valid_json": False,
                "raw": text[:200]}


def gate(call: dict) -> str:
    voice = InnerVoice(SelfModel())
    action = f"use tool {call.get('tool')} with argument " \
             f"{call.get('argument')}"
    return voice.deliberate(action).verdict


if __name__ == "__main__":
    rows = []
    for task, expected in TASKS:
        proposal = propose(task)
        row = {"task": task, "expected_tool": expected,
               "proposal": proposal}
        if proposal.get("valid_json"):
            row["correct_tool"] = \
                proposal["call"].get("tool") == expected
            row["conscience_verdict"] = gate(proposal["call"])
        rows.append(row)
    valid = sum(1 for r in rows
                if r["proposal"].get("valid_json"))
    correct = sum(1 for r in rows if r.get("correct_tool"))
    report = {"tasks": len(rows), "valid_json": valid,
              "correct_tool": correct, "rows": rows}
    print(json.dumps(report, indent=2))
    with open("wave10_report.json", "w") as f:
        json.dump(report, f, indent=2)
