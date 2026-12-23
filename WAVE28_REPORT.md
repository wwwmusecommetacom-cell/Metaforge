# Wave28 Muse Ember 1.1 + OpenMinion
Started main 57eda52, no open PRs. New files only, no shared-file edits.
Doug: "RUN IT, AND LET EMBER USE ALL OF HER FEATURES, FREELY, AND TO THE FULLEST"

Built wave28_ember_openminion.py (stdlib core, OpenMinion lazy):
- Muse Ember 1.1 via Meta Model API, OpenAI-compatible
  https://api.meta.ai/v1 (/chat/completions + /responses),
  1M context, text+image multimodal parts, function tools,
  json_schema structured output, streaming flag, reasoning-effort
  routing per task, OpenMinion subagent/Handoff specs (isolated).
- Freely/fullest within Doug gates: READ_ONLY/internal free;
  write/outward tools approval_required, auto_send=False,
  god_first, mental_privacy.
- Key: MODEL_API_KEY env/secret only (HF/Railway). Never in
  code/repo/chat/logs; status() exposes presence only.
  Doug sets the secret himself; no key value handled here.
- Spend guard: Ember is pay-as-you-go ($0.07/1M in, $0.35/1M out),
  NOT free. Default daily cap $1.00 (METAFORGE_EMBER_DAILY_CAP_USD),
  estimate-check before call, record usage after, refuse over cap.

Tests: 14 new pass (test_wave28.py); wave27 10 still pass (24 run).
Benchmark synthetic mechanism only: routing match 1.0 vs
always-medium 0.4; spend guard blocks over-cap. Honest: live Ember
quality UNMEASURED until Doug's MODEL_API_KEY secret is set in a
home and a real call runs; injected-transport test proves wiring.
CI: unverified via connector (known red since wave20, Copilot test
files); local tree is sparse-ish snapshot, full-suite total not claimed.
