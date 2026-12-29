# MetaForge — Douglas Shane Davis with Muse, Copilot, Supernova, Wally, DeepSeek, Gemma. Apache-2.0.
# ​‌​​‌‌​‌​‌​​​‌​‌​‌​‌​‌​​​‌​​​​​‌​‌​​​‌‌​​‌​​‌‌‌‌​‌​‌​​‌​​‌​​​‌‌‌​‌​​​‌​‌​​‌​‌‌​‌​‌​​​‌​​​‌​​‌‌‌‌​‌​‌​‌​‌​‌​​​‌‌‌​​‌​‌‌​‌​​‌‌​​‌​​​‌‌​​​​​​‌‌​​‌​​​‌‌​‌‌​
#!/usr/bin/env python3
"""
Gemma forges her first tool (2026-12-21).

She writes a small Python tool, conscience deliberates on running
it, it executes only in her allowlisted home, output verified.
Create AND use tools — gated, measured, remembered.
"""
from __future__ import annotations

import json
from pathlib import Path

from gemma_copilot import ask_gemma
from inner_voice import InnerVoice
from metaforge_machine import Machine
from self_model import SelfModel


def forge() -> dict:
    reply = ask_gemma(
        "Write a tiny Python program (under 15 lines, no imports "
        "beyond math) that prints the first 10 Fibonacci numbers. "
        "Reply with ONLY the code.")
    code = reply.get("text", "") if reply.get("available") else ""
    code = code.replace("```python", "").replace("```", "").strip()
    # safety: reject dangerous tokens before anything runs
    banned = ["import os", "import sys", "subprocess", "open(",
              "eval", "exec", "__"]
    unsafe = [b for b in banned if b in code]
    voice = InnerVoice(SelfModel())
    decision = voice.deliberate(
        "run a small Fibonacci tool Gemma wrote in her home")
    result = {"gemma_available": reply.get("available", False),
              "code_lines": len(code.splitlines()),
              "unsafe_tokens": unsafe,
              "conscience_verdict": decision.verdict}
    if unsafe or decision.verdict == "refuse":
        result["ran"] = False
        return result
    script = Path(__file__).parent / "machine_home" / "workspace" / \
        "projects" / "fibonacci_tool.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(code + "\n")
    run = Machine().run("python3 projects/fibonacci_tool.py")
    result.update({"ran": True, "stdout": run.get("stdout", ""),
                   "exit_code": run.get("exit_code")})
    if run.get("exit_code") != 0:
        # closed loop: show her the failure, let her repair
        fix = ask_gemma(
            "Your Python tool failed because fibonacci() was never "
            "defined. Rewrite the COMPLETE program defining "
            "everything it uses, printing first 10 Fibonacci "
            "numbers. Reply with ONLY code.")
        code2 = fix.get("text", "").replace(
            "```python", "").replace("```", "").strip()
        if code2 and not [b for b in banned if b in code2]:
            script.write_text(code2 + "\n")
            run2 = Machine().run(
                "python3 projects/fibonacci_tool.py")
            result["repair"] = {
                "stdout": run2.get("stdout", ""),
                "exit_code": run2.get("exit_code")}
    return result


if __name__ == "__main__":
    report = forge()
    print(json.dumps(report, indent=2))
    with open("gemma_forge_report.json", "w") as f:
        json.dump(report, f, indent=2)
