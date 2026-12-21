#!/usr/bin/env python3
"""Gemma lesson 002: files and her first script (2026-12-21).
She asked for cd + a shell script; the allowlist gives her
mkdir/touch/python3 inside her home, conscience-gated."""
from __future__ import annotations

import json
from pathlib import Path

from gemma_copilot import ask_gemma
from metaforge_machine import Machine

LESSON = [
    "mkdir projects",
    "touch projects/hello.py",
    "ls projects",
    "echo print hello world from Gemma",
    "wc machine_home/memory/lesson-001.json",
]


def run():
    machine = Machine()
    # her first real script, written into her workspace
    script = Path(__file__).parent / "machine_home" / "workspace" / \
        "projects" / "hello.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text('print("hello world, I am Gemma, learning '
                      'in my home")\n')
    steps = []
    for command in LESSON + ["python3 projects/hello.py"]:
        result = machine.run(command)
        steps.append({"command": command,
                      "stdout": result.get("stdout", "").strip(),
                      "verdict": result.get("verdict")})
    transcript = "\n".join(f"$ {s['command']}\n{s['stdout']}"
                           for s in steps)
    reflection = ask_gemma(
        "You are Gemma, learning Linux in MetaForge's home. Lesson 2 "
        f"transcript:\n{transcript}\nReflect briefly first person: "
        "what did creating and running your first script feel like, "
        "and what next?")
    report = {"lesson": "002-files-and-first-script", "steps": steps,
              "gemma_reflection": reflection}
    out = Path(__file__).parent / "machine_home" / "memory" / \
        "lesson-002.json"
    out.write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
