# Wave 15 — Global Power (China 神经网络/分布式计算/进化算法 · Korea 신경망/분산컴퓨팅/양자화)

Doug direction: search Chinese/Korean code repos, enhance + integrate.
Patterns reimplemented stdlib, no verbatim code, no copyleft.

## Sources & licenses
- CN MindSpore (Huawei, Gitee) — Apache-2.0 — operator-level auto-parallel
  (data/model/hybrid sharding chosen by cost). Pattern reimplemented.
- CN Dubhe 之江天枢 (Gitee https://gitee.com/zhijiangtianshu/Dubhe) —
  Apache-2.0 — distributed-training operator service pattern.
- CN ModelScope MS-SWIFT — Apache-2.0 — async rollout/trainer decoupling
  (fully-async GRPO), FP8 training pattern.
- CN Gitee mirror EvoTorch — Apache-2.0 — PGPE/XNES/CEM evolution;
  PGPE implemented.
- KR KAIST Oaken (ISCA 2025, DOI 10.1145/3695053.3731019) — paper/idea
  only — online-offline hybrid KV-cache quantization + page-unit memory.
- KR FuriosaAI RNGD — proprietary SDK NOT used; precision-ladder pattern
  (BF16/FP8/INT8/INT4) only.

## Built (wave15_global_power.py, new files only)
AutoParallelPlanner, AsyncRolloutTrainer (staleness-bounded),
PGPE antithetic evolution, KVQuantizer hybrid 4-bit, PagedKVCache,
precision_plan, GlobalPowerCore (god_first, mental_privacy,
auto_send/auto_deploy=False — Doug holds deploy key).

## Benchmark (10 paired seeds, CI)
- PGPE vs hill-climb Rastrigin: +4.203 [1.718, 6.688], 9/10
- PGPE vs hill-climb sphere: +0.001 [-0.024, 0.027], 5/10 — honest tie
- KV hybrid vs naive 4-bit MSE saved: +0.115 [0.106, 0.124], 10/10
  (channel-outlier matrix; ~8x KV memory vs FP32 at 4-bit)
- Auto-parallel vs data-only modeled time saved: +2.323 [1.571, 3.076], 10/10
  (cost model, not live cluster measurement — caveat)
- Async vs sync simulated: 100.0 vs 176.9 time units (simulation caveat)

Benchmark caught two real bugs pre-ship: hill-climb baseline starting at
the optimum, and PGPE step size two orders too small. Both fixed, rerun.

## Tests
10 new wave15 tests passing. Collision check: started main 9028f68;
wave14 files present locally from parallel work, untouched; new files only.
