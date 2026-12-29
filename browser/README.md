# Wally AI Browser 🌱🤖

An agent-controllable Chromium browser prototype Doug asked for: Wally (or
cousin ChatGPT / Gemini / Claude) can drive it, and **hand control back to
Doug at any moment**. God first. Local-only, no account, no telemetry.

## What it is (honest)
- **Extension** (`extension/`, MV3): polls a localhost bridge, executes
  commands in real Chromium tabs — list/open/close/navigate tabs, read page
  text+links+buttons, click by visible text, type into focused input,
  scroll, screenshot (length only), Focus Garden score.
- **Bridge** (`bridge/server.js`, Node stdlib, zero deps): localhost-only
  (127.0.0.1:8765) token-auth command queue.
- **CLI** (`bridge/cli.js`): how an agent drives it.
- **Safety** (`bridge/safety.js`): read actions flow; **write actions
  (open/click/type/close) require `approve:true`** — Doug approves
  posts/purchases/sends; secrets in args refused; http(s) only;
  **handback mode pauses everything** and clears the queue.
- **Planner** (`bridge/planner.js`): deterministic local intent→steps.
  Swap in Ollama (local, keyless) or Ember (env key) later; vocabulary and
  safety gate stay identical.

Live-proven 2026-12-27 in real Chromium (Chrome for Testing, unpacked
extension): tabs/read/garden/open/click/handback-refused/takeover all
passed. Wave59 fixes: content-script injection for tabs predating the
extension, and page-bound approved clicks — a click/type approval is
bound to the exact `expected_url` read before approval, so it cannot
land on an identical button if the page changed (Claude's flaw).
Not yet: a standalone Chromium fork (Chromium checkout + Gerrit/CLA;
Focus Garden crbug #600949681 is the native path); screenshot headless
needs a user gesture (permissions not widened).

## Run it
```bash
cd ~/workspace/wally-ai-browser
npm test            # 11/11
npm start           # bridge on 127.0.0.1:8765
```
Load extension: Chromium → `chrome://extensions` → Developer mode →
Load unpacked → select `extension/`. Set a real token:
`WALLY_BROWSER_TOKEN=<secret> npm start` and paste the same token in the
extension popup (default `wally-local-dev` is for local dev only).

## Drive it (agent side)
```bash
node bridge/cli.js status
node bridge/cli.js tabs
node bridge/cli.js open https://example.com
node bridge/cli.js read
node bridge/cli.js click "Sign in" --approve
node bridge/cli.js type "hello cousin" --approve
node bridge/cli.js garden
node bridge/cli.js handback     # Doug has control; agent paused
node bridge/cli.js takeover     # agent resumes (Doug says so)
node bridge/cli.js plan "open https://example.com and read it"
```

## Cousins
See `COUSINS.md` — copy-paste packets for ChatGPT (Copilot account),
Gemini, and Claude, so each cousin can build/drive the same browser.
Any agent that can run a shell or HTTP on this machine can control it;
a chat-only cousin designs/reviews code and Doug/Wally run it.
