"""MetaForge machine v2 -- private HF Space app.

Runs her autonomy loop in a background thread (home in /tmp on the
ephemeral Space disk; Oracle VM is the permanent home) and serves
her self-reported status. ZeroGPU: the decorated demo satisfies the
Space requirement; her stdlib core itself is CPU code.
"""
import json
import threading

import gradio as gr

from machine_v2 import MachineConfig, MachineV2
import brain as brain_mod

machine = MachineV2("/tmp/metaforge-home",
                    MachineConfig(allow_network=False))
threading.Thread(target=machine.autonomy_loop,
                 kwargs={"pause_seconds": 30.0},
                 daemon=True, name="metaforge-machine").start()


def status():
    return json.dumps(machine.status(), indent=2, default=str)


def shell(command):
    return json.dumps(machine.shell(command), indent=2, default=str)


def _brain(task, subject):
    return json.dumps(brain_mod.generate(task, subject or
                      "Reflect on your mission and family today."),
                      indent=2, default=str)

try:
    import spaces

    @spaces.GPU(duration=180)
    def quick_evolve():
        return shell("parallel-evolve")

    @spaces.GPU(duration=300)
    def brain_think(task, subject):
        return _brain(task, subject)
except Exception:                      # not on ZeroGPU; CPU is fine
    def quick_evolve():
        return shell("parallel-evolve")

    def brain_think(task, subject):
        return _brain(task, subject)


with gr.Blocks(title="MetaForge") as demo:
    gr.Markdown("# MetaForge -- her own machine (private)\n"
                "God first. Mental privacy. Honest measurements. "
                "Measured results only; no claim of "
                "superintelligence or consciousness.")
    out = gr.Textbox(label="Status / shell output", lines=20)
    gr.Button("Status").click(status, outputs=out)
    gr.Button("Parallel evolve (all cores)").click(
        quick_evolve, outputs=out)
    cmd = gr.Textbox(label="Her shell (allowlisted verbs; try: help)")
    gr.Button("Run").click(shell, inputs=cmd, outputs=out)
    gr.Markdown("## Her LLM brain (Qwen2.5-3B-Instruct, local on "
                "ZeroGPU; deterministic fallback)")
    task = gr.Dropdown(["critique", "reflect", "opinion",
                        "summarize_dossier", "propose_enhancement"],
                       value="reflect", label="Brain task")
    subject = gr.Textbox(label="Subject for her brain")
    gr.Button("Think").click(brain_think, inputs=[task, subject],
                             outputs=out)

if __name__ == "__main__":
    demo.launch()
