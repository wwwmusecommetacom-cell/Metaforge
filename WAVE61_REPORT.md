# Wave 61 — xAI cookbook

Doug: clone https://github.com/xai-org/xai-cookbook.git and integrate
into all. Integrated as patterns in Metaforge's own stdlib code,
credited, no example code copied verbatim, no xAI key, no spend,
no live calls, all gates False. PR only — Doug holds the merge key.

## Source (credited)
- xai-org/xai-cookbook, Beta Testing License (Copyright (c) 2025
  X.AI LLC), head 251399f, 30 examples (recipes/guides/apps on the
  @grok/sdk TypeScript SDK, realtime voice agents, X-data notebooks).
  Cloned locally at ~/workspace/xai-cookbook for static inspection;
  no example code was run.

## Built
`wave61_xai_cookbook.py` (new isolated files only; no shared files
touched, so no collision with collaborator work):
- knowledge index of all 30 examples with license credit;
- prompt-caching stable-prefix plan + cache-hit check (volatile
  timestamp up top breaks the cache; compaction cost noted);
- layered prompt-injection scanner (instruction override, secret
  exfiltration, role hijack, tool coercion) -> hold_for_doug;
- human-approval run (refund-agent pattern): stop before a
  consequential action, Doug approves/rejects, resume from a stored
  snapshot; approval executes nothing by itself;
- reasoning-effort eval picker: cheapest effort still good enough;
- docs-to-cited-answers plan with metadata filter, claims graded
  proven/reported/alleged/belief per cited span;
- database-over-MCP read-only SQL guard (single SELECT only);
- receipts double-read diff (flag disagreeing cells);
- reviews-to-themes counter/ranker;
- media/voice/X-data/bug-fix/meeting/CSV patterns as plans only.

Gates: auto_send/auto_merge/auto_deploy/auto_spend/network/
live_calls all False, status awaiting_doug.

## Benchmark / tests
Benchmark fixture: stable-prefix cache hit true, injection flagged
+ clean text passes, approval resume state preserved and executes
nothing, effort pick = medium (cheapest passing), SELECT ok /
DELETE blocked, double-read flags the disagreeing total cell,
index = 30 examples.
Tests: test_wave61.py, 8/8 pass locally (sparse wave checkout;
full suite not rerun, remote CI to be read on the PR).

## Honest loss
Patterns/plans only — no live xAI/Grok calls, no key/spend; the
media, voice, and X-search examples were not run. Doug decides
whether any live adapter is ever enabled.
