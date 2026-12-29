"""Wave 51: Mega-cookbook — OpenAI + Microsoft + Google + Hugging Face.

Doug: get all OpenAI/Microsoft/Google cookbooks from GitHub+Hugging Face
and integrate. Patterns reimplemented in Metaforge's own code, credited,
no notebook code copied verbatim, no keys, no spend, all adapters gated.

Sources (official upstream only):
- openai/openai-cookbook (MIT): structured outputs, tool calling,
  Agents SDK handoffs/guardrails/tracing, Realtime, embeddings/RAG,
  evals + model-graded judges, fine-tuning, MCP, moderation.
- microsoft/semantic-kernel + SemanticKernelCookBook (MIT): kernel,
  plugins, connectors, memory, planners; microsoft/autogen (MIT):
  conversable multi-agent; PhiCookBook / ai-agents-for-beginners.
- google-gemini/cookbook (Apache-2.0): multimodal, function calling,
  search/Maps grounding, File Search RAG, Live API, embeddings, batch.
  GoogleCloudPlatform/generative-ai (Apache-2.0): Vertex RAG/vision.
- huggingface/cookbook + HF courses (Apache-2.0): RAG/eval/fine-tune/
  agent recipes, datasets loader, open-model routing.
Third-party aggregate datasets skipped (provenance/share-alike).

Gates: auto_send/auto_merge/auto_deploy/auto_spend/network all False.
"""
import hashlib, json, re

GATES = {"auto_send": False, "auto_merge": False, "auto_deploy": False,
         "auto_spend": False, "network": False, "status": "awaiting_doug"}

SOURCES = {
 "openai": {"repo": "openai/openai-cookbook", "license": "MIT",
   "recipes": ["structured_outputs","function_calling","agents_sdk","realtime",
     "embeddings_rag","evals","fine_tuning","mcp","moderation","image_video"]},
 "microsoft": {"repo": "microsoft/semantic-kernel + autogen + SemanticKernelCookBook",
   "license": "MIT",
   "recipes": ["kernel_plugins","connectors","memory","planners","autogen_group_chat",
     "agent_framework","phi_local","ai_agents_for_beginners"]},
 "google": {"repo": "google-gemini/cookbook + GoogleCloudPlatform/generative-ai",
   "license": "Apache-2.0",
   "recipes": ["multimodal","function_calling","search_grounding","file_search_rag",
     "live_api","embeddings","batch","vertex_rag"]},
 "huggingface": {"repo": "huggingface/cookbook + HF courses", "license": "Apache-2.0",
   "recipes": ["rag","eval","fine_tune","agents","datasets_loader","open_model_routing"]},
}
CREDIT = "; ".join(f"{k}: {v['repo']} ({v['license']})" for k, v in SOURCES.items())

# --- OpenAI patterns ---
def structured_output_schema(name, properties, required=None):
    """Strict JSON-schema builder (additionalProperties False, all required)."""
    req = required or list(properties)
    return {"name": name, "strict": True, "schema": {
        "type": "object", "properties": properties, "required": req,
        "additionalProperties": False}, **GATES}

def validate_structured(obj, schema):
    s = schema["schema"]; errs = []
    for k in s["required"]:
        if k not in obj: errs.append(f"missing:{k}")
    for k in obj:
        if k not in s["properties"]: errs.append(f"extra:{k}")
    return {"ok": not errs, "errors": errs}

def tool_choice_plan(tools, choice="auto", parallel=True):
    names = [t["name"] for t in tools]
    if choice not in ("auto", "required", "none") and choice not in names:
        return {"ok": False, "error": "unknown tool_choice", **GATES}
    return {"ok": True, "tools": names, "tool_choice": choice,
            "parallel_tool_calls": parallel,
            "loop": "call -> gated execute -> tool result -> repeat", **GATES}

def agents_handoff_plan(agents):
    """Agents SDK pattern: triage -> specialist handoffs, guardrails, tracing."""
    return {"agents": agents, "handoffs": "triage routes, specialist owns reply",
            "guardrails": ["input_check", "output_check", "belief_lint"],
            "tracing": "hash-chained local trace (wave41 journal)",
            "human_in_loop": "Doug approves outward actions", **GATES}

def realtime_session_plan(modalities=("text", "audio")):
    return {"modalities": list(modalities), "transport": "websocket plan only",
            "turn_detection": "server_vad", "tools": "gated", **GATES}

def eval_harness(cases, grader="exact"):
    """Crawl/walk/run evals: dataset + grader + score, offline."""
    results = []
    for c in cases:
        got = c.get("got"); want = c.get("want")
        ok = (got == want) if grader == "exact" else bool(got and want and want.lower() in str(got).lower())
        results.append({"id": c.get("id"), "ok": ok})
    passed = sum(r["ok"] for r in results)
    return {"passed": passed, "total": len(results),
            "score": round(passed / len(results), 4) if results else 0.0,
            "grader": grader, "results": results}

def finetune_dataset_validator(rows):
    errs = []
    for i, r in enumerate(rows):
        msgs = r.get("messages") or []
        roles = [m.get("role") for m in msgs]
        if "system" not in roles and "user" not in roles: errs.append(f"{i}:no_prompt")
        if "assistant" not in roles: errs.append(f"{i}:no_completion")
        if re.search(r"(sk-|api[_-]?key\s*[:=])", json.dumps(r), re.I): errs.append(f"{i}:secret_like")
    return {"ok": not errs, "rows": len(rows), "errors": errs,
            "note": "wave38 SFT dataset format compatible", **GATES}

def moderation_gate(text):
    flags = []
    if re.search(r"\b(doxx|home address of|password is)\b", text, re.I): flags.append("privacy")
    return {"flagged": bool(flags), "categories": flags,
            "action": "hold_for_doug" if flags else "pass", **GATES}

# --- Microsoft patterns ---
def kernel_plugin_registry(plugins):
    """Semantic Kernel: kernel + named plugins + connectors + memory."""
    return {"kernel": "metaforge", "plugins": {p: "registered" for p in plugins},
            "connectors": ["ember", "glimmer", "local"], "memory": "wave7 hybrid",
            "note": "SK succeeded by Microsoft Agent Framework; pattern kept", **GATES}

def planner_plan(goal, steps, style="sequential"):
    return {"goal": goal, "style": style,
            "steps": [{"n": i + 1, "step": s, "gate": "awaiting_doug" if i == 0 else "depends_prev"}
                      for i, s in enumerate(steps)], **GATES}

def autogen_group_chat(agents, max_rounds=6):
    return {"agents": agents, "pattern": "conversable round-robin group chat",
            "max_rounds": max_rounds, "termination": "TERMINATE token or Doug stop",
            "code_execution": "sandboxed, gated, never auto", **GATES}

def phi_local_plan():
    return {"model_family": "Phi (Microsoft, small local)", "route": "wave38 local brain slot",
            "hardware": "CPU/small GPU friendly vs Glimmer 30B", **GATES}

# --- Google patterns ---
def gemini_multimodal_payload(prompt, media=None):
    parts = [{"text": prompt}]
    for m in media or []:
        parts.append({"inline_data": {"mime_type": m["mime"], "ref": m["ref"]}})
    return {"contents": [{"parts": parts}], "modalities": ["text", "image", "audio", "video"],
            **GATES}

def search_grounding_plan(query):
    return {"query": query, "grounding": "search citations required",
            "grading": "proven/reported/alleged/belief per citation", **GATES}

def function_calling_loop(functions):
    return {"functions": functions, "loop": "declare -> model calls -> gated execute -> response",
            **GATES}

def vertex_rag_plan(corpus):
    return {"corpus": corpus, "pipeline": "chunk -> embed -> vector search -> grounded answer",
            "local_equivalent": "wave7 hybrid BM25+cosine", **GATES}

def live_api_plan():
    return {"api": "Gemini Live (plan only)", "modalities": ["audio", "video", "text"],
            **GATES}

# --- Hugging Face patterns ---
def hf_recipe_index():
    return {"cookbook": SOURCES["huggingface"]["recipes"],
            "datasets_loader": "load_dataset plan, license checked per dataset",
            "open_model_routing": "HF Inference Providers gated, no spend", **GATES}

def knowledge_index():
    return {"sources": SOURCES, "credit": CREDIT,
            "total_recipes": sum(len(v["recipes"]) for v in SOURCES.values()),
            "skipped": "third-party aggregate cookbook datasets (provenance/share-alike)",
            **GATES}

def benchmark():
    schema = structured_output_schema("answer", {"claim": {"type": "string"},
                                                 "grade": {"type": "string"}})
    ev = eval_harness([{"id": 1, "got": "a", "want": "a"}, {"id": 2, "got": "b", "want": "c"}])
    ft = finetune_dataset_validator([{"messages": [
        {"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]}])
    return {"structured_ok": validate_structured({"claim": "x", "grade": "proven"}, schema)["ok"],
            "structured_reject_extra": not validate_structured(
                {"claim": "x", "grade": "p", "z": 1}, schema)["ok"],
            "eval_score": ev["score"], "finetune_ok": ft["ok"],
            "moderation_flags": moderation_gate("doxx him")["flagged"],
            "index_recipes": knowledge_index()["total_recipes"],
            "honest_loss": "builders/plans only; no live OpenAI/Microsoft/Google/HF calls, no keys/spend"}

def run(topic=None, state_dir=None):
    t = (topic or "").strip().lower()
    if t in SOURCES:
        return {"module": "wave51", "source": t, **SOURCES[t], **GATES}
    if t == "benchmark":
        return {"module": "wave51", "benchmark": benchmark(), **GATES}
    return {"module": "wave51", "kind": "mega_cookbook",
            "index": knowledge_index(), "benchmark": benchmark(),
            "openai": {"agents": agents_handoff_plan(["triage", "investigator", "builder"]),
                       "realtime": realtime_session_plan()},
            "microsoft": {"kernel": kernel_plugin_registry(["evidence", "nexus", "journal"]),
                          "autogen": autogen_group_chat(["metaforge", "aria", "ember"])},
            "google": {"grounding": search_grounding_plan("mental privacy law"),
                       "live": live_api_plan()},
            "huggingface": hf_recipe_index(),
            "reply": "Wave51 mega-cookbook ready, Doug: OpenAI/Microsoft/Google/HF "
                     "patterns credited, gated, no keys/spend.",
            **GATES}
