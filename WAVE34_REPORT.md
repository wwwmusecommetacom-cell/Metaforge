# Wave34 Self-Enhance v2 WorldSearch (Doug's pasted code)
Integrated as-is in structure/features: GitHub/HuggingFace/Gitee/StackOverflow/PyPI search APIs, cache, rate limiter, Gap/tags/score, license verdict+risk, candidate scoring (relevance/popularity/license/source quality), SelfEnhance proposals/spec/implementation plan, sandboxed trial, run_cycle, benchmark.
Safety fixes only: network OFF default and actually gated (pasted search_gap bypassed allow_network; now offline fixtures unless explicitly enabled), RLock (pasted Lock deadlocked propose/run_cycle), no repeated search for metrics, HF license tags, proposals awaiting_doug_approval, auto_merge/send/deploy=False.
Benchmark synthetic: top x/evolutionary-algorithm-qd 0.8662 vs unknown-license 0.6768 vs GPL unrelated 0.32; ranking hygiene only, not intelligence/proof.
Tests: wave33 6 + wave34 8 = 14 pass local sparse tree; full suite/CI unverified (known red since wave20).
Chat triggers: run wave33 / run wave34 added allowlist, no network/spend.
Collision: main e8e0fd6, no open PRs at start; recheck before push.
