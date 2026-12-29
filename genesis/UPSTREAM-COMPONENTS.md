# Upstream component register

This register records candidate projects discovered during research. It is not a legal opinion and is not a substitute for inspecting the exact source revision distributed with a build.

| Project | Repository | License finding from reviewed sources | Genesis use |
|---|---|---|---|
| LangGraph | https://github.com/langchain-ai/langgraph | MIT; checkpoint package provides persistence interfaces. | Orchestration and durable execution |
| Mem0 | https://github.com/mem0ai/mem0 | Apache-2.0 per repository README. | Memory extraction and retrieval |
| Letta | https://github.com/letta-ai/letta | Exact active source and license need pinned-revision verification; repository says active code moved to letta-code. | Alternative stateful-agent runtime |
| Inspect AI | https://github.com/UKGovernmentBEIS/inspect_ai | MIT per repository citation metadata. | Agent evaluation harness |
| OpenHands | https://github.com/All-Hands-AI/OpenHands | MIT core reported by repository; verify each runtime component. | Isolated coding-agent runtime |
| OWASP ZAP | https://github.com/zaproxy/zaproxy | Apache-2.0 headers in reviewed source. | Passive/authorized DAST |
| Trivy | https://github.com/aquasecurity/trivy | Apache-2.0. | SCA, secrets, IaC and image scans |
| OSV-Scanner | https://github.com/google/osv-scanner | Apache-2.0; verify exact tag LICENSE. | Dependency vulnerability scan |
| Gitleaks | https://github.com/gitleaks/gitleaks | MIT; upstream describes feature-complete status. | Secret detection |
| Semgrep CE | https://github.com/semgrep/semgrep | CE engine LGPL-2.1; rules have distinct licenses. | SAST |

No upstream source code is bundled in this Genesis prototype. The integration registry contains links and summaries only; the prototype implements its own small orchestration and API code.


## International additions reviewed in 5.0

| Project | Source | License note | Use status |
|---|---|---|---|
| Qwen-Agent | https://github.com/QwenLM/Qwen-Agent | Apache-2.0 | Reviewed; not vendored |
| TencentDB-Agent-Memory | https://github.com/TencentCloud/TencentDB-Agent-Memory | MIT | Reviewed; not vendored |
| EXAONE Cookbook | https://github.com/LGAI-Research/EXAONE-Cookbook | BSD-3-Clause-LG AI Research License; model terms separate | Reviewed; not vendored |
| K-EXAONE 2.0 | https://github.com/LG-AI-EXAONE/K-EXAONE-2.0 | Apache-2.0 model license per upstream | Model too large for Termux; no local install |
| Kakao Kanana | https://github.com/kakao/kanana | Verify exact model checkpoint terms | Reviewed; not vendored |
| Naver Korean Safety Benchmarks | https://github.com/naver-ai/korean-safety-benchmarks | MIT | Dataset candidate; not bundled |

## OpenMinion — integrated in Genesis 6.0

- Repository: https://github.com/OpenMinion/openminion
- License: Apache-2.0 (verify the exact release and transitive dependencies before redistribution)
- Role: optional local agent runtime and model-provider/tool orchestration layer.
- Integration: Genesis uses the documented local HTTP API; it does not vendor OpenMinion's Python runtime.
- Guardrails: turn submission disabled by default; loopback URL only; explicit operator attestation; bounded request timeout; inspect health, posture and tool exposure.
- Important limitation: Genesis does not technically enforce OpenMinion's internal permission policy. Configure read-only defaults, disable unsandboxed host command execution, and require approval for writes in OpenMinion itself. The empty `forced_tools` list is not a substitute for a sandbox.
- Status: mock API integration tests pass; a real provider-backed OpenMinion turn has not yet been verified on Android Termux.
