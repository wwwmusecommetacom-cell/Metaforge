# Wave29 — Chat with Metaforge

Doug: "CAN I CHAT WITH HER WALLY" / "YES, THAT WAY I CAN TELL HER
WHAT I WANT HER TO INVESTIGATE AND TELL HER TO TRIGGER SELF
ENHANCEMENTS AND STUFF"

- GET /chat mobile chat page on daemon (localhost:7860/chat)
- POST /api/chat {message}
- Plain chat -> Muse Ember brain (MODEL_API_KEY env/secret only,
  wave28 spend cap, system: god_first, mental_privacy, graded
  evidence, lawful, no auto send/post/deploy/merge)
- investigate: <topic> queues lawful investigation plan item
  (state/chat_queue.json, auto_send=False)
- enhance: <idea> queues self-enhancement proposal,
  status=awaiting_doug, auto_merge=False (Doug gate)
- help/status local, no Ember spend
- Chat history memory-only, not persisted (mental privacy);
  only explicit commands queued
- Access: loopback always; public homes require
  METAFORGE_CHAT_TOKEN header (protect Doug's Ember key/spend)
- Tests: 9 new wave29 + 14 wave28 = 23 pass. Live Ember reply
  unmeasured here (injected transport proves wiring); Doug's
  Termux key is the live proof.

Termux restart (single paste, then paste key when prompted):
cd ~/Metaforge && git fetch origin && git reset --hard origin/main && read -s -p "Paste Ember key: " MODEL_API_KEY; echo; export MODEL_API_KEY; python3 daemon.py
Then open http://localhost:7860/chat
