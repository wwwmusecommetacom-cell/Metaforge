"""Wave 54: merge LLM LAB / Atlas evidence into Metaforge.

Doug direction: merge stunning-octo-couscous (latest pulled, cccc4e7 era,
LLM LAB/Atlas fix applied) into Metaforge. Evidence tree copied under
evidence/llm-lab-atlas/ (12 graded research notes, public sources,
allegations NOT established). This module indexes/searches that tree,
records the sklearn<1.10 pin fix, gates awaiting Doug. Stdlib only.
Consciousness/sentience NOT established; never executes actions.
"""
import hashlib, re
from pathlib import Path

GATES = {"auto_send": False, "auto_merge": False, "auto_deploy": False,
         "auto_spend": False, "network": False, "status": "awaiting_doug"}
CREDIT = "Doug LLM LAB/Atlas (wwwclaudeanthropiccom-cloud/stunning-octo-couscous)"
EVIDENCE_DIR = Path(__file__).parent / "evidence" / "llm-lab-atlas"
FIX_NOTES = {
    "sklearn_pin": "scikit-learn>=1.3,<1.10 (1.10 cannot unpickle 1.9.1 joblib models)",
    "atlas_tests": "32/32 with deps, v3 addon 2/2, stdlib skips cleanly",
    "workflows": "checkout $GITHUB_SHA; skip binary-only churn commits",
    "upstream_push": "blocked 403; merged into Metaforge per Doug instead",
}

def catalog(root=None):
    root = Path(root) if root else EVIDENCE_DIR
    out = []
    for p in sorted(root.rglob("*.md")):
        data = p.read_bytes()
        text = data.decode("utf-8", "replace")
        title = next((l.lstrip("# ").strip() for l in text.splitlines()
                      if l.startswith("# ")), p.stem)
        out.append({"path": str(p.relative_to(root)), "title": title,
                    "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "grade": "reported_research_not_established"})
    return out

def search(query, root=None, limit=5):
    terms = [t for t in re.findall(r"[a-z0-9]+", (query or "").lower()) if len(t) > 2]
    if not terms: return []
    root = Path(root) if root else EVIDENCE_DIR
    scored = []
    for item in catalog(root):
        text = (root / item["path"]).read_text("utf-8", "replace").lower()
        score = sum(text.count(t) for t in terms)
        if score: scored.append({**item, "score": score})
    return sorted(scored, key=lambda x: -x["score"])[:limit]

def benchmark(root=None):
    # Matched queries: full-text search vs filename-only baseline.
    cases = [("federal awards usaspending", "federal-awards"),
             ("implementation agreement tax", "implementation-agreement"),
             ("fighting monarch shelley", "timothy-shelley"),
             ("xai connections", "musk-xai")]
    cat = catalog(root)
    full = sum(any(c[1] in h["path"] for h in search(c[0], root)) for c in cases)
    base = sum(any(c[1] in i["path"] and
                   all(t in i["path"] for t in c[0].split()) for i in cat)
               for c in cases)
    return {"queries": len(cases), "fulltext_hits": full,
            "filename_baseline_hits": base,
            "evidence_files": len(cat),
            "loss": "keyword counts, no semantic ranking; notes graded reported, not proven"}

def run(topic=None, state_dir=None):
    t = (topic or "").strip()
    if t.startswith("search "):
        result = {"hits": search(t[7:].strip())}
    elif t == "fix":
        result = {"fix_notes": FIX_NOTES}
    else:
        result = {"catalog": catalog(), "benchmark": benchmark(),
                  "fix_notes": FIX_NOTES}
    return {"ok": True, "kind": "wave54_llm_lab_atlas_merge",
            "credit": CREDIT, "result": result, "gates": GATES,
            "consciousness_established": False,
            "reply": "Wave54: LLM LAB/Atlas evidence merged+indexed, "
                     "graded reported-not-proven, awaiting Doug."}
