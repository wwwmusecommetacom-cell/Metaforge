# Wave 37 EXPONENTIAL — Ember brain, self-enhance, hot reload

Doug (2026-12-25): exponentially enhance, max power/intelligence,
Ember as brain, self-enhance own source, hot reload. Explicit
approval to process/run repo and push/create.

## Built
- `wave37_exponential.py` (stdlib, offline default): Brain router
  (Ember primary when MODEL_API_KEY present, wave28 spend cap,
  cache/meter/log, deterministic local AUPR fallback, belief-
  marking lint), ensemble (AUPR+investigator+planner+red-team,
  parallel), knowledge graph from wave reports (10 entities,
  35 edges), memory consolidation, curriculum self-tests.
- Self-enhance own source: AST analysis of allowlisted .py,
  10 real proposals (w37-001..010: split solve_problem 75 lines,
  handle_message 90/18 branches, tick 142/35, benchmarks, etc.;
  w37-010 belief lint + brain cache implemented in this wave),
  sandbox trial (temp copy + tests, real tree untouched),
  queue awaiting_doug, `approve proposal <id>` writes patch
  FILE only. Never auto-merge/deploy/push.
- Hot reload: allowlisted modules, mtime watcher, rollback to
  previous module object on failure, audit log, /health version
  + module versions + brain mode.
- Chat: `brain: ember|local|auto`, `run brain`, `run wave37`,
  `run reload`/`run hotreload`, `run self-enhance37`,
  `approve proposal <id>`.

## Benchmark (honest)
6 matched problems wave37 vs wave36: avg confidence parity
0.5654 = 0.5654 (ensemble reuses wave36 solver — gains are
agreement 1.0, 5 critique points/problem, cache hit, 10
proposals, KG — NOT smarter core answers yet). Live Ember
quality unmeasured without Doug's key in this environment
(mock transport tested). Synthetic problems.

## Tests
New test_wave37.py 12/12. Full suite `unittest discover -s
tests`: 559 OK. Root wave35/36/37/29/31: 33 OK.
Remote CI: unverified (connector cannot read check-runs).

## Gates
god_first, mental_privacy, auto_send=False, auto_merge=False,
auto_deploy=False, network off by default, Ember key env only,
spend cap, beliefs marked, lawful only. Doug holds deploy key.

## Termux
```
cd ~/Metaforge && git pull && sv restart metaforge; sleep 2; curl -s localhost:7860/health; echo
```
Hidden Ember key prompt (paste key only in Termux, never chat):
```
read -s -p "MODEL_API_KEY: " MODEL_API_KEY; echo; export MODEL_API_KEY; cd ~/Metaforge && sv restart metaforge
```
Try:
```
curl -s -X POST localhost:7860/api/chat -H 'Content-Type: application/json' -d '{"message":"run brain"}'
curl -s -X POST localhost:7860/api/chat -H 'Content-Type: application/json' -d '{"message":"run self-enhance37"}'
curl -s -X POST localhost:7860/api/chat -H 'Content-Type: application/json' -d '{"message":"run reload"}'
```
