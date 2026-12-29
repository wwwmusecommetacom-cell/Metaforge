"""Wave 48: Meta Model Cookbook integration (Doug: integrate everywhere).

Source: github.com/meta-models/meta-model-cookbook @ a734562, MIT License
Copyright (c) Meta Platforms, Inc. and affiliates. Patterns reimplemented
in Metaforge's own code with credit; no recipe code copied verbatim.

Adopted per section:
01 API fundamentals: chat/stream/tool-loop/structured/cache-prefix/reasoning
   effort/vision/long-context packing/retry-backoff/search-grounding builders
   for Ember (api.meta.ai/v1, MODEL_API_KEY env only, spend gated).
02 Agent patterns: agent loop, interleaved reasoning+tools, context manager,
   validated in-place edits, alert-fatigue strict-JSON probe.
03 Use cases: chart explainer, screenshot bugfix, doc gen, sandbox exec plan,
   multi-agent orchestration plan (all gated plans, no auto-exec).
04 Muse code: append-only audit log, deterministic replay, staged approvals,
   contained execution, immutable guardrails, subagent fanout, goal tracking,
   bundled skills registry.
05 Image / 06 Voice / 07 SAM / 09 Image-video / 10 Realtime voice:
   adapter request builders, gated: no keys, no spend, awaiting_doug.
08 Ember: python-to-rust plan, organizing images with subagents,
   find-the-one-photo search plan.

Gates: auto_send/auto_merge/auto_deploy/auto_spend all False.
"""
import hashlib, json, os, re, time

GATES = {"auto_send": False, "auto_merge": False, "auto_deploy": False,
         "auto_spend": False, "network": False}
CREDIT = "Patterns adapted from meta-models/meta-model-cookbook (MIT, Meta Platforms, Inc.)"
BASE_URL = "https://api.meta.ai/v1"
MODEL = "muse-spark-1.3"  # cookbook default; Ember model configurable
CONTEXT_WINDOW = 1_048_576

INDEX = {
 "01_api_fundamentals": ["chat_completions","streaming","tool_calling","structured_output",
   "prompt_caching","reasoning_tokens","vision_input","long_context","error_handling","search_grounding"],
 "02_agent_patterns": ["agent_loop_basics","interleaved_reasoning","managing_context",
   "validated_in_place_edits","alert_fatigue_copilot"],
 "03_use_cases": ["chart-explainer","screenshot_bugfix","visionclaw","doc_generation",
   "web_design","iterative_game_dev","sandbox_execution","multi_agent_orchestration"],
 "04_muse_code": ["append_only_audit_log","deterministic_replay","staged_approvals",
   "contained_execution","immutable_guardrails","subagent_fanout","goal_tracking","bundled_skills"],
 "05_muse_image": ["image_api_fundamentals","backyard_restyle","anchored_generation","image_editing_with_reasoning"],
 "06_muse_voice": ["voice_api_fundamentals","voice_chess_cua"],
 "07_sam": ["api_basics","video_to_sticker_pack","headlocked_speech_bubble_captions"],
 "08_muse_ember": ["python_to_rust","organizing_images_with_subagents","find_the_one_photo"],
 "09_muse_image_video": ["multi_shot_story","stage_by_stage_explainer","single_image_product_ad",
   "precise_multi_turn_edit","muse_code_image_tool"],
 "10_muse_realtime_voice": ["voice_relay_with_vision","voice_coding_agent",
   "macos_voice_computer_use","livekit_and_pipecat"],
}

# --- 01 API fundamentals: request builders (no network, no key read) ---
def ember_request(messages, stream=False, tools=None, schema=None,
                  reasoning_effort="medium", cache_prefix=None, vision=None,
                  search_grounding=False, model=MODEL):
    msgs = list(messages)
    if vision:
        msgs.append({"role": "user", "content": [
            {"type": "text", "text": vision.get("prompt", "Describe this image.")},
            {"type": "image_url", "image_url": {"url": vision["url"]}}]})
    req = {"url": BASE_URL + "/chat/completions", "model": model, "messages": msgs,
           "stream": stream, "reasoning_effort": reasoning_effort,
           "auth": "Bearer $MODEL_API_KEY (env only, never in code)",
           "status": "awaiting_doug", **GATES}
    if tools: req["tools"] = tools; req["tool_loop"] = "detect call -> execute gated -> feed result back -> repeat"
    if schema: req["response_format"] = {"type": "json_schema", "json_schema": schema}
    if cache_prefix: req["cache_prefix_hash"] = hashlib.sha256(cache_prefix.encode()).hexdigest()[:16]
    if search_grounding: req["search_grounding"] = {"citations": "inline", "verify": "graded evidence"}
    return req

def retry_policy(status, attempt):
    """Backoff with jitter; never retry client errors (cookbook 01/09)."""
    if 400 <= status < 500 and status not in (408, 429):
        return {"retry": False, "reason": "client error"}
    return {"retry": attempt < 5, "delay_s": min(30, 2 ** attempt), "jitter": True}

def pack_long_context(docs, budget_tokens=CONTEXT_WINDOW // 2):
    """Pack repo-scale context, stable prefix first for cache reuse."""
    packed, used = [], 0
    for name, text in sorted(docs.items()):
        est = len(text) // 4
        if used + est > budget_tokens: continue
        packed.append(name); used += est
    return {"packed": packed, "est_tokens": used, "budget": budget_tokens}

def validate_structured(obj, schema):
    """Minimal schema check: required keys + primitive types."""
    errs = []
    for k in schema.get("required", []):
        if k not in obj: errs.append(f"missing {k}")
    for k, spec in schema.get("properties", {}).items():
        if k in obj and spec.get("type") == "number" and not isinstance(obj[k], (int, float)):
            errs.append(f"{k} not number")
        if k in obj and spec.get("type") == "string" and not isinstance(obj[k], str):
            errs.append(f"{k} not string")
    return {"valid": not errs, "errors": errs}

# --- 02 Agent patterns ---
def agent_loop(goal, max_steps=10):
    return {"goal": goal, "loop": "perceive -> reason -> act (gated) -> observe -> reflect",
            "max_steps": max_steps, "interleaved_reasoning_tools": True, **GATES}

def manage_context(turns, keep_recent=20):
    if len(turns) <= keep_recent: return {"turns": turns, "summarized": 0}
    return {"turns": [{"role": "system", "content": f"[summary of {len(turns)-keep_recent} earlier turns]"}]
            + turns[-keep_recent:], "summarized": len(turns) - keep_recent}

def validated_edit(text, old, new):
    """Search-and-replace only if old occurs exactly once (cookbook 02/04)."""
    n = text.count(old)
    if n != 1: return {"ok": False, "occurrences": n, "reason": "must match exactly once"}
    return {"ok": True, "result": text.replace(old, new, 1)}

def alert_fatigue(alerts):
    """Ground patterns in noisy feed; strict-JSON self-assessment."""
    from collections import Counter
    c = Counter(a.get("kind", "unknown") for a in alerts)
    return {"patterns": [{"kind": k, "count": v} for k, v in c.most_common()],
            "probe": "ask before acting", "output": "strict JSON", **GATES}

# --- 03 Use cases: gated plans ---
def use_case_plan(name, topic=""):
    plans = {
      "chart-explainer": "vision input -> structured chart reading -> graded summary",
      "screenshot_bugfix": "screenshot -> locate UI bug -> validated edit proposal -> Doug gate",
      "doc_generation": "long-context pack -> structured doc -> claim lint",
      "sandbox_execution": "contained exec, no network, timeout, audit log",
      "multi_agent_orchestration": "subagent fanout -> nexus registry routing -> synthesis",
      "visionclaw": "vision agent plan, gated actions only",
      "web_design": "image+code plan, publish gated",
      "iterative_game_dev": "loop: generate -> sandbox test -> reflect",
    }
    return {"use_case": name, "topic": topic, "plan": plans.get(name, "unknown use case"),
            "status": "awaiting_doug", **GATES}

# --- 04 Muse code patterns ---
class AuditLog:
    """Append-only hash-chained audit log + deterministic replay."""
    def __init__(self): self.entries = []
    def append(self, event):
        prev = self.entries[-1]["hash"] if self.entries else "genesis"
        h = hashlib.sha256((prev + json.dumps(event, sort_keys=True)).encode()).hexdigest()
        self.entries.append({"event": event, "prev": prev, "hash": h}); return h
    def replay(self):
        prev = "genesis"
        for e in self.entries:
            if e["prev"] != prev: return {"valid": False}
            if hashlib.sha256((prev + json.dumps(e["event"], sort_keys=True)).encode()).hexdigest() != e["hash"]:
                return {"valid": False}
            prev = e["hash"]
        return {"valid": True, "events": len(self.entries)}

GUARDRAILS = ["God first", "mental privacy", "graded evidence", "no hacking/doxxing/harassment",
              "Doug holds deploy key", "no token sale/mainnet", "beliefs marked opinion"]
def staged_approval(action):
    return {"action": action, "stages": ["propose", "inspect", "doug_approve", "execute", "audit"],
            "guardrails_immutable": GUARDRAILS, "status": "awaiting_doug", **GATES}
def subagent_fanout(tasks):
    return {"tasks": tasks, "parallel": True, "synthesis": "parent restates full deliverable", **GATES}
def goal_tracking(goal):
    return {"goal": goal, "checkpoints": ["proposed", "building", "tested", "merged", "verified live"], **GATES}
SKILLS = ["cookbook-api", "agent-loop", "validated-edits", "audit-replay", "subagent-fanout",
          "image-adapter", "voice-adapter", "sam-adapter", "realtime-voice-adapter"]

# --- 05/06/07/09/10 modality adapters (gated, no keys/spend) ---
def modality_adapter(kind, prompt=""):
    kinds = {"image": "05_muse_image", "voice": "06_muse_voice", "sam": "07_sam",
             "image_video": "09_muse_image_video", "realtime_voice": "10_muse_realtime_voice"}
    if kind not in kinds: return {"ok": False, "reason": f"unknown modality {kind}"}
    return {"ok": True, "modality": kind, "section": kinds[kind], "prompt": prompt,
            "recipes": INDEX[kinds[kind]], "key_present": bool(os.environ.get("MODEL_API_KEY")),
            "status": "awaiting_doug_no_spend", **GATES}

# --- 08 Ember recipes ---
def ember_recipe(name, topic=""):
    plans = {"python_to_rust": "profile -> translate hot path -> cargo test -> benchmark vs python",
             "organizing_images_with_subagents": "fanout subagents per folder -> vision tags -> index",
             "find_the_one_photo": "vision search over library -> ranked candidates -> Doug picks"}
    return {"recipe": name, "topic": topic, "plan": plans.get(name, "unknown"),
            "brain": "ember", "status": "awaiting_doug", **GATES}

def benchmark():
    total = sum(len(v) for v in INDEX.values())
    edit_ok = validated_edit("a b a", "b", "c")["ok"]
    edit_reject = not validated_edit("a a", "a", "c")["ok"]
    log = AuditLog(); log.append({"x": 1}); log.append({"y": 2})
    return {"sections": len(INDEX), "recipes_indexed": total,
            "validated_edit_ok": edit_ok, "validated_edit_reject_ambiguous": edit_reject,
            "audit_replay_valid": log.replay()["valid"],
            "retry_client_error": retry_policy(400, 0)["retry"] is False,
            "retry_429": retry_policy(429, 1)["retry"] is True,
            "structured_valid": validate_structured({"a": "x"}, {"required": ["a"],
                "properties": {"a": {"type": "string"}}})["valid"],
            "modalities": [modality_adapter(k)["ok"] for k in
                           ("image", "voice", "sam", "image_video", "realtime_voice")]}

def run(topic=None, state_dir=None):
    t = (topic or "status").strip().lower()
    if t in ("", "status", "index"):
        return {"wave": 48, "credit": CREDIT, "sections": {k: len(v) for k, v in INDEX.items()},
                "recipes_total": sum(len(v) for v in INDEX.values()),
                "benchmark": benchmark(), **GATES}
    if t.startswith("image"): return modality_adapter("image", topic)
    if t.startswith("voice"): return modality_adapter("voice", topic)
    if t.startswith("sam"): return modality_adapter("sam", topic)
    if t.startswith("ember"): return ember_recipe("organizing_images_with_subagents", topic)
    return use_case_plan(t.split()[0], topic)

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
