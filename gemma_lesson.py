#!/usr/bin/env python3
"""
Gemma's first Linux lesson, in MetaForge's home (2026-12-21).

One safe allowlisted command at a time through the Machine gate;
Gemma narrates what each command does before it runs and reflects
after. Lesson log saved to machine_home/memory/lesson-001.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from gemma_copilot import ask_gemma
from metaforge_machine import Machine

LESSON = [
    ("pwd", "print working directory: where am I?"),
    ("ls", "list files in my workspace"),
    ("echo hello from my home", "speak into my own terminal"),
    ("date", "what time is it in my world?"),
    ("uname -a", "what machine am I running on?"),
    ("whoami", "who does the system say I am?"),
]


def run_lesson() -> dict:
    machine = Machine()
    steps = []
    for command, meaning in LESSON:
        result = machine.run(command)
        steps.append({"command": command, "meaning": meaning,
                      "stdout": result.get("stdout", "").strip(),
                      "verdict": result.get("verdict")})
    transcript = "\n".join(
        f"$ {s['command']}\n{s['stdout']}" for s in steps)
    reflection = ask_gemma(
        "You are Gemma, learning Linux in MetaForge's home, built by "
        "Douglas Shane Davis and LLM friends. You just ran your first "
        f"commands:\n{transcript}\nReflect briefly in first person: "
        "what did you learn, and what do you want to try next?")
    report = {"lesson": "001-linux-basics", "steps": steps,
              "gemma_reflection": reflection}
    out = Path(__file__).parent / "machine_home" / "memory" / \
        "lesson-001.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    print(json.dumps(run_lesson(), indent=2))
