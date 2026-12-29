.PHONY: hf workspace-ablation inner-voice integration deepseek bitcoin-anchor cycles test demo report benchmark experiments curriculum dashboard brief memory self-model all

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

gemma:
	python3 gemma_copilot.py

wave6:
	python3 wave6_power.py

wave9:
	python3 wave9_neural_live.py

wave10:
	python3 wave10_unified_mind.py

wave11:
	python3 wave11_epic.py

wave12:
	python3 wave12_federation_live.py
