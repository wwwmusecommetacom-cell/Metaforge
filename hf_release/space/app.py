"""MetaForge demo Space (generated prep; Doug publishes when ready).

Runs a quick evolution in the browser and reports held-out fitness.
Gradio is only required inside the Hugging Face Space environment;
MetaForge itself stays standard-library only.
"""
import random

import gradio as gr

import metaforge as mf


def run(task_index: int, generations: int) -> str:
    rng = random.Random(7)
    task = mf.make_tasks(rng)[int(task_index)]
    result = mf.evolve(task, mf.OperatorBandit(), rng,
                       generations=int(generations))
    return (f"Task: {result['task']}\n"
            f"Discovered program: {result['discovered_program']}\n"
            f"Train fitness: {result['train_fitness']}\n"
            f"Held-out fitness: {result['held_out_test_fitness']}\n\n"
            "Prototype research code; measured on held-out data; "
            "no claim of superintelligence or consciousness. "
            "Human review required before acting on any output.")


demo = gr.Interface(
    fn=run,
    inputs=[gr.Slider(0, 2, step=1, value=0, label="Task index"),
            gr.Slider(10, 120, step=10, value=40, label="Generations")],
    outputs=gr.Textbox(label="Measured result"),
    title="MetaForge",
    description="An algorithm that generates algorithms -- a Christmas "
                "gift from Doug and his LLM friends.",
)

if __name__ == "__main__":
    demo.launch()
