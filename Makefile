.PHONY: hf workspace-ablation inner-voice integration deepseek bitcoin-anchor cycles test demo report benchmark experiments curriculum dashboard brief memory self-model all enhance cookbook optimizer evals retrieval tracing hf-release

test:
	python3 -m unittest discover -s tests -v

demo:
	python3 metaforge.py --seed 7 --generations 60

report:
	python3 run_all.py --seed 7 --generations 60

benchmark:
	python3 benchmark.py --seeds 10 --generations 40

memory:
	python3 run_all.py --quick --seed 7 --memory-out memory.json

self-model:
	python3 self_model.py

experiments:
	python3 experiments.py --seeds 10 --generations 40

curriculum:
	python3 curriculum.py --seed 7 --rounds 8

dashboard: report
	python3 dashboard.py

brief: report
	python3 ai_collaborator.py

all: test report benchmark experiments curriculum dashboard brief

workspace-ablation:
	python3 workspace_ablation.py --seeds 20 --generations 40

inner-voice:
	python3 inner_voice.py

integration:
	python3 integration.py

deepseek:
	python3 deepseek_gifts.py

bitcoin-anchor:
	python3 bitcoin_anchor.py

cycles:
	python3 cycle_engine.py

hf:
	python3 hf_integrations.py

bridge:
	python3 openai_bridge.py

external:
	python3 external_integrations.py

plugin:
	python3 copilot_plugin.py

google-cloud:
	python3 google_cloud_integrations.py --rpc

genai-ollama:
	python3 genai_ollama.py

anthropic:
	python3 anthropic_adapter.py

agents:
	python3 agents_memory.py

ide-neural:
	python3 ide_neural.py

models:
	python3 model_registry.py

machine:
	python3 metaforge_machine.py

enhance:
	python3 enhance.py --seeds 3 --generations 40

cookbook:
	python3 cookbook.py

optimizer:
	python3 program_optimizer.py --seeds 5 --generations 40

evals:
	python3 eval_harness.py

retrieval:
	python3 retrieval.py

tracing:
	python3 tracing.py

hf-release:
	python3 hf_release.py

wave2-benchmark:
	python3 benchmark_wave2.py --seeds 15 --generations 40 --workers 3

qd:
	python3 quality_diversity.py --seeds 5 --generations 40

gepa:
	python3 gepa_reflection.py --seeds 5 --generations 40

checkpoint:
	python3 checkpoint.py

tune:
	python3 checkpoint.py --tune

daemon:
	python3 daemon.py

nexus:
	python3 nexus_bridge.py

investigator:
	python3 investigator.py

wave3:
	python3 benchmark_wave3.py

tool-forge:
	python3 tool_forge.py

knowledge:
	python3 knowledge_base.py

machine-v2:
	python3 machine_v2.py --cycles 9

machine-benchmark:
	python3 machine_v2.py --benchmark

autonomy:
	python3 autonomy.py

federation:
	python3 federation.py
