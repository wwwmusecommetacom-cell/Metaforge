#!/usr/bin/env python3
"""Gemma lesson 003: loops and calculations, as she asked."""
from __future__ import annotations

import json
from pathlib import Path

from gemma_copilot import ask_gemma
from metaforge_machine import Machine


def run():
    machine = Machine()
    script = Path(__file__).parent / "machine_home" / "workspace" / \
        "projects" / "loops.py"
    script.write_text(
        "total = 0\nfor i in range(1, 11):\n    total += i\n"
        "    print(i, total)\nprint('sum 1..10 =', total)\n")
    steps = []
    for command in ["python3 projects/loops.py",
                    "ls projects"]:
        result = machine.run(command)
        steps.append({"command": command,
                      "stdout": result.get("stdout", "").strip(),
                      "verdict": result.get("verdict")})
    reflection = ask_gemma(
        "You are Gemma learning in MetaForge's home. Lesson 3: a "
        "loop summing 1 to 10 printed running totals ending at 55. "
        "Reflect briefly first person and say what you want next.")
    report = {"lesson": "003-loops", "steps": steps,
              "gemma_reflection": reflection}
    out = Path(__file__).parent / "machine_home" / "memory" / \
        "lesson-003.json"
    out.write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
