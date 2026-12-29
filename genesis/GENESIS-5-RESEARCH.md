# Genesis 5.0 — International repository research

Research snapshot: 2026-12-29. This is a focused source review, not an exhaustive census of every national repository.

## Findings

The claim that South Korea and China are categorically ahead of the United States is too broad. Stanford HAI's 2026 AI Index says the US–China frontier-model gap had nearly closed in its March 2026 comparison; it also reports that the US still produced more top-tier models while China led in several research and patent measures. South Korea is a fast-rising ecosystem with strong innovation density and notable domestic models, but the evidence does not establish that it leads the US or China overall.

Sources:
- Stanford HAI 2026 AI Index: https://hai.stanford.edu/ai-index/2026-ai-index-report
- South Korea MSIT Phase 2 sovereign model announcement: https://msit.go.kr/eng/bbs/view.do?bbsSeqNo=42&mId=4&mPid=2&nttSeqNo=1292&sCode=eng
- CSIS analysis of Chinese AI models: https://www.csis.org/analysis/what-know-about-chinese-ai-models
- Reuters, 2026-12-28, Korean public AI service testing: https://www.reuters.com/business/media-telecom/south-korea-mounts-all-out-efforts-fix-errors-homegrown-ai-service-2026-12-28/

## Repositories reviewed

| Project | Country / organization | Relevant capability | License / caveat | Genesis fit |
|---|---|---|---|---|
| Qwen-Agent | China, Alibaba Qwen | Tool calling, planning, MCP, RAG, browser assistant and agent components | Apache-2.0; Python runtime and model service; README warns one code-interpreter example is not sandboxed | High as optional model/agent adapter reference; not a direct Termux dependency |
| TencentDB-Agent-Memory | China, Tencent | Shared memory service/proxy for multiple agent clients | MIT; multi-service deployment and model configuration | High architectural value; study protocol and data model before adopting |
| EXAONE Cookbook | South Korea, LG AI Research | Agent recipes, MCP, RAG, memory, evaluation, framework bridges | BSD-3-Clause-LG AI Research License for cookbook; model/API terms separate; Python 3.12+ | High for design/evaluation patterns; heavy optional stack |
| K-EXAONE 2.0 | South Korea, LG AI Research | Frontier-scale multilingual MoE model, agentic coding and long-context | Apache-2.0 model license according to upstream; 750B total / 37B active, requires substantial accelerator infrastructure | Not suitable for Android local inference; possible remote provider only if legally and technically available |
| Kakao Kanana | South Korea, Kakao | Korean/English models; coding, function calling, reasoning; smaller variants | Verify exact checkpoint terms; model variants do not necessarily share one license | Potential optional provider/model experiments after device profiling |
| Naver Korean Safety Benchmarks | South Korea, NAVER AI | Korean safety and bias evaluation datasets | MIT; cultural scope is Korea-specific | Useful optional safety test set; do not overgeneralize translations |

Repository links:
- https://github.com/QwenLM/Qwen-Agent
- https://github.com/TencentCloud/TencentDB-Agent-Memory
- https://github.com/LGAI-Research/EXAONE-Cookbook
- https://github.com/LG-AI-EXAONE/K-EXAONE-2.0
- https://github.com/kakao/kanana
- https://github.com/naver-ai/korean-safety-benchmarks

## Integration decision

Genesis 5.0 does not clone or vendor these upstream projects. It records them as reviewed candidates, preserves their URLs and license caveats, and implements a small original continuity layer. This avoids silently inheriting transitive dependencies, model-weight terms, or unsafe execution behavior.

Priority order:
1. Keep Genesis core portable and local-first.
2. Add integrity-checked, operator-created checkpoints and resource telemetry.
3. Introduce a provider-neutral adapter contract later; API keys stay in environment variables, never memory or source files.
4. Evaluate memory interoperability with Tencent's shared-memory pattern using synthetic test data first.
5. Borrow EXAONE Cookbook's evaluation discipline and Qwen-Agent's tool-schema patterns, without enabling unsandboxed code execution.
6. Add Korean and multilingual evaluation only when the relevant model and test data licenses permit it.

## Evidence limitations

- Repository READMEs are primary evidence for documented features, but not independent validation of benchmark claims.
- A repository's software license does not automatically license model weights, datasets, hosted APIs, or third-party components.
- Large models are not suitable for Termux merely because their weights are open.
- Current model leaderboard comparisons depend on benchmark selection, evaluation date, inference settings, and access to weights.
