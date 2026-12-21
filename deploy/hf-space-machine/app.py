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

machine = MachineV2("/tmp/metaforge-home",
                    MachineConfig(allow_network=False))
threading.Thread(target=machine.autonomy_loop,
                 kwargs={"pause_seconds": 30.0},
                 daemon=True, name="metaforge-machine").start()


def status():
    return json.dumps(machine.status(), indent=2, default=str)


def shell(command):
    return json.dumps(machine.shell(command), indent=2, default=str)


try:
    import spaces

    @spaces.GPU
    def quick_evolve():
        return shell("parallel-evolve")
except Exception:                      # not on ZeroGPU; CPU is fine
    def quick_evolve():
        return shell("parallel-evolve")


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

if __name__ == "__main__":
    demo.launch()
