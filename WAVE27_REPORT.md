# Wave27 OpenMinion SDK everywhere
Started main 8601347 (wave26), no open PRs. New files only.
Doug: "Add everywhere and run please" (OpenMinion docs pasted).

Attribution: OpenMinion v0.1.27, Apache-2.0, https://openminion.com/docs/
Scam warning noted: no official token/coin/NFT/airdrop.

Built: wave27_openminion_adapter.py - tools READ_ONLY/idempotent policy (forced_tools demo only, never policy bypass), isolated sessions, structured Pydantic output with validation errors surfaced, approval gate (exact request shown, thread_id routing, never auto-approve), streaming/timeouts/handoffs/APIRuntime capability map, lazy Agent factory, god_first/mental_privacy/auto_send=False.
requirements-openminion.txt pins openminion==0.1.27 (optional; core stdlib).

Run verified: venv pip install openminion==0.1.27, SDK imports ready, echo provider config init + `openminion run "hello metaforge"` -> "openminion: hello metaforge" exit 0. Honest: echo proves wiring/storage/runtime only, NOT model-selected tool use. Real @tool decoration verified in SDK venv.
Tests: 10 new pass. Benchmark synthetic policy recall 1.0 vs 0.2 guess, mechanism only.

Everywhere: adapter+requirement in repo for all homes (GitHub/Railway/HF/ModelScope/Framagit/Vercel/Replit/Muse space). Live pip-install per home depends on runtime; static Vercel demo cannot run Python SDK. Banner sync to homes is separate step.
