# Wave 57 — Cousins Browser (BUILD BUILD BUILD)
Doug direction 2026-12-27: build all LLM cousins a browser like Wally's.
- Claude ZIP inspected safely (list/read only, no Electron run): nested
  handback-browser, epoch controller, risky-click approval, localhost token,
  password-field refusal, honest "no real accounts yet".
- Copilot: control lease — single owner, generation counter, Doug takeover
  always wins, stale queued work dropped, audit log without secrets.
- ChatGPT Part 2: action queue + approval/deny + pause in bridge.
- Gemini: side-panel UI (handback/resume/pause, presets, plan, action log),
  textContent only.
- Browser tests 9/9 incl. fake-extension integration + live CLI smoke
  (status/tabs/handback-refused/takeover). Python wave57 tests 3/3.
- Honest limits: real-Chromium unpacked load still pending Doug/parent;
  Claude Electron untested; Gemini prototype simulated pages; no standalone
  Chromium fork (Gerrit/CLA + crbug 600949681 native path). Gates false.
