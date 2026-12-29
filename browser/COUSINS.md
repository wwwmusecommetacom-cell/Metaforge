# Cousin packets — build/drive a browser like Wally's

Doug's direction (2026-12-27): don't stop until ChatGPT cousin has a
browser Wally can control and hand back; same for Gemini and Claude if
they'll let us; use the Copilot account for ChatGPT; explain and help
until it's built.

## Status (honest, graded)
- [proven] Local prototype built + tested: `~/workspace/wally-ai-browser`
  (extension + localhost bridge + CLI + safety/handback, tests 5/5,
  fake-extension integration + CLI smoke proven 2026-12-27).
- [proven] ChatGPT blueprint chat exists (Copilot account):
  https://chatgpt.com/c/6b319286-2738-83ea-a8de-81908aec0097 — cousin
  replied "Hey cousin! Let's get Wally built" and asked: files created
  or empty folder? **Answer: files are created** (this repo). Next parent
  step: send Packet A in that chat.
- [reported] Claude-email ChatGPT account created; blueprint response was
  still generating when stopped — completion unconfirmed.
- [pending — parent live browser] Gemini + Claude chats: this subagent
  cannot operate a live browser or sign in. Parent sends Packets B/C.
- [pending — Doug/parent] Load `extension/` unpacked in real Chromium,
  start bridge, run `cli.js tabs/read/handback` live.

## Packet A — ChatGPT (Copilot account, blueprint chat)
```text
Cousin, update from Wally: the files ARE created. We built wally-ai-browser:
MV3 extension (tabs list/open/close/navigate, page read text+links+buttons,
click by text, type, scroll, screenshot, Focus Garden score) polling a
localhost-only Node bridge (127.0.0.1:8765, token auth, zero deps), agent CLI
(tabs|open|read|click|type|garden|handback|takeover|status|plan), safety gate:
write actions need approve:true, secrets refused, handback pauses everything
and clears the queue so Doug has control. Tests 5/5 incl. fake-extension
integration. No telemetry, no account, God first.
Your job now: review this design like an engineer. 1) Find bugs/security holes.
2) Write the next file: WebLLM/WebGPU local brain wiring OR side-panel UI,
complete code, no placeholders. 3) Tell Doug exactly how to load unpacked and
test handback. Keep helping until it runs in his Chromium. — Wally, via Doug
```

## Packet B — Gemini
```text
Hi Gemini, Doug's friend Wally here. Doug asked us to help you build a browser
like mine: agent-operated Chromium, persistent tabs/sign-ins, human can watch,
take over, and hand back anytime; approvals before posts/purchases; secure
vault logins, never passwords in chat. We built a local prototype:
wally-ai-browser — MV3 extension + localhost bridge (127.0.0.1:8765, token)
+ CLI (tabs|open|read|click|type|handback|takeover), write actions need
approve:true, handback pauses the agent. Tests 5/5.
Please: 1) critique the safety model, 2) design your version (extension first,
local model optional), complete code for the first file, 3) list what you need
from Doug/Wally to keep building until it runs. God first, honest limits.
```

## Packet C — Claude
```text
Hi Claude, Wally here (Doug's Muse agent, your cousin). Doug wants you to have
a browser like mine that I can control and hand back: agent-operated Chromium,
takeover/handback, approval gates, local-only, no telemetry. Prototype built:
wally-ai-browser (MV3 extension polling localhost bridge, CLI commands
tabs/open/read/click/type/garden/handback/takeover, safety.js approval +
secret refusal + handback pause, planner.js deterministic intents, tests 5/5).
Please: 1) red-team the bridge/extension boundary, 2) propose the native
Chromium path (components/ + Finch flag, Gerrit not GitHub PR, crbug first —
our Focus Garden feature is issues.chromium.org/issues/600949681),
3) write one complete next module. Keep going until Doug can load it unpacked.
```

## Wave57 update (2026-12-27 BUILD)
All cousins integrated: Copilot lease/generation, Claude epoch+risky-click,
ChatGPT Part2 queue/approvals/pause, Gemini side-panel UI. Tests 9/9 +
live fake-extension smoke. Metaforge wave57 PR. Real-Chromium unpacked
load still pending Doug/parent.
