# Genesis 5.0 integration plan

## Adopt in stages, not as a dependency pile

| Priority | Upstream | Role in Genesis | Integration approach | Main caveat |
|---|---|---|---|---|
| P0 | LangGraph — https://github.com/langchain-ai/langgraph | Durable stateful orchestration, pause/resume, human-in-the-loop | Evaluate a small Python service or LangGraph.js adapter; start with one workflow and persistent checkpointer | Use disk/DB-backed persistence, not in-memory saver; constrain checkpoint deserialization |
| P0 | Inspect AI — https://github.com/UKGovernmentBEIS/inspect_ai | Reproducible model/agent evaluations | Build a small benchmark suite for memory, evidence quality and tool-use boundaries | Prefer deterministic graders; model grading requires calibration |
| P0 | OWASP ZAP — https://github.com/zaproxy/zaproxy | Defensive web-app security testing | Run passive baseline scans against Genesis staging/localhost; active scans only in isolated authorized test environments | Active scans send attack payloads; never point at third-party systems |
| P0 | Trivy — https://github.com/aquasecurity/trivy | Dependency, filesystem, container, IaC and secret scanning | Add pinned CLI invocation in CI/local security gate | Scanner DB and tool versions affect results |
| P0 | OSV-Scanner — https://github.com/google/osv-scanner | Dependency advisory matching | Add lockfile scanning alongside Trivy | Coverage depends on package ecosystem and advisory data |
| P1 | Mem0 — https://github.com/mem0ai/mem0 | Memory extraction, retrieval and entity relations | Prototype behind a memory adapter; compare with Genesis JSON vault on a fixed benchmark | OSS SDK performance may differ from proprietary hosted platform; assess data handling |
| P1 | Letta — https://github.com/letta-ai/letta | Stateful agent identity and archival memory | Evaluate as an alternative agent runtime, not an automatic second memory database | README points to newer active source; verify current repository, license and deployment path |
| P1 | OpenHands — https://github.com/All-Hands-AI/OpenHands | Sandboxed software engineering agent runtime | Use only in a separate container/VM with explicit workspace mounts and action approval | Never run generated code directly on the host; verify exact component licenses |
| P2 | Gitleaks — https://github.com/gitleaks/gitleaks | Secret detection | Run on Genesis source and git history | Upstream README says feature-complete with security fixes only; reassess maintenance path |
| P2 | Semgrep CE — https://github.com/semgrep/semgrep | Static code analysis | Use CE engine and individually licensed rule packs | Engine is LGPL-2.1; rule licenses vary and must be checked per ruleset |

## Why these selections

- LangGraph is a practical orchestration candidate because its documented persistence model separates thread checkpoints from cross-thread stores and supports resuming interrupted work.
- Inspect AI provides a reusable evaluation harness with tool-use and multi-turn support; it is a better fit for measuring reliability than inventing only dashboard metrics.
- Mem0 and Letta are competing approaches worth benchmarking, not both mandatory dependencies. Genesis should retain a portable export format so it can switch providers.
- OpenHands is a runtime candidate for future code-writing tasks, but its sandbox boundary is a prerequisite, not an optional convenience.
- ZAP, Trivy, OSV-Scanner, Gitleaks and Semgrep form a layered defensive security gate. They should produce machine-readable evidence (e.g. SARIF/JSON) and never be treated as a single complete security verdict.

## License and supply-chain policy

1. Pin each dependency to an exact release and commit hash.
2. Store upstream URL, commit, license identifier, copyright notices and local modifications in a dependency manifest.
3. Read the actual LICENSE file and review transitive dependencies before distribution; repository README claims are only a starting point.
4. For Semgrep, verify licenses on every ruleset. The CE engine license does not automatically cover every rule pack.
5. Do not copy snippets from repositories without preserving their license and attribution requirements.
6. Generate an SBOM and run dependency, secret and license scans before release.
7. Keep a rollback path and update policy for every external scanner/runtime.

## Proposed system boundary

- Browser UI: local dashboard and manual review.
- Local API: loopback-only prototype; no model credentials or shell tool.
- Orchestrator: typed tasks, bounded steps, explicit time/token budgets, checkpointing.
- Agent roles: planner, evidence researcher, implementer, critic and safety reviewer; role outputs are evidence objects with citations and confidence, not privileged instructions.
- Memory adapter: portable canonical records; optional Mem0/Letta backend behind an interface.
- Evaluation service: Inspect AI and deterministic local tests; all scores versioned and repeatable.
- Security gate: ZAP + Trivy + OSV-Scanner + secret/SAST checks on owned repositories and isolated test targets.
- Approval service: separate human decision record; agent output cannot self-approve or grant its own permissions.

## Release gates for the next milestone

- Repeated-run task success and variance reported on a fixed benchmark set.
- Memory capture/retrieval/update/abstention tests pass.
- Process restart and corrupted checkpoint tests pass.
- Approval bypass tests fail closed.
- All network targets and filesystem mounts are allowlisted.
- No unresolved critical/high security findings without documented exception.
- SBOM, dependency licenses, and provenance manifest included in release.


## International projects reviewed for Genesis 5.0

- China: Qwen-Agent (agent/tool interface), TencentDB-Agent-Memory (shared persistent memory).
- South Korea: EXAONE Cookbook (agent and evaluation recipes), K-EXAONE and Kakao Kanana (model candidates), Naver Korean Safety Benchmarks (language-specific safety evaluation).

See `GENESIS-5-RESEARCH.md` for source URLs, scope, licenses and cautions. None of these upstream projects is vendored or installed in Genesis 5.0.

## Continuity Engine

Genesis 5.0 adds operator-created snapshots, SHA-256 checkpoint verification, checkpoint inventory and host/process resource telemetry. Snapshot creation is refused when the memory chain fails verification. Automatic restoration is intentionally not implemented; it requires an explicit, separately reviewed restore design.

## Genesis 6.0 implementation status

- **OpenMinion:** optional loopback HTTP bridge implemented against the documented `/v1/health`, `/v1/runtime/posture`, `/v1/tools/exposure`, and `/v1/turn` surfaces. Turn submission is disabled by default, requires a server environment opt-in and per-turn operator attestation. A mock integration test covers the contract. Real OpenMinion provider behavior still needs device-side validation.
- **Portable memory:** canonical PLTMS 1.0 vault now resides in the Genesis local data directory, with full SHA-256 chain validation. Valid browser cache migration is supported. The event notebook remains a separate bounded browser telemetry cache.
- **Learning:** prediction, observed outcome, operator feedback and score records are stored for later benchmark analysis. No model training or automatic code changes occur.
- **Continuity:** checkpoints now cover core event memory, approvals, PLTMS and learning observations. Automatic restore remains intentionally absent.
- **Evaluation:** deterministic local UI suite expanded to ten architecture/integration invariants; Node test suite includes a mock OpenMinion server.

OpenMinion is not a replacement for the Genesis safety boundary. Its own permissions, tools and execution posture must be configured and inspected independently.
