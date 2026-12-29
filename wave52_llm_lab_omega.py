"""Wave 52: LLM LAB + OMEGA SANTA integration overlay.

Doug uploaded INTEGRATION_WITH_METAFORGE overlay description:
LLM LAB tabular ML + OMEGA SANTA offline problem packages, bridges
export to nexus_bridge ClaimLedger as reported (not proven).
Stdlib reimplementation: no recovered artifacts copied, no network,
no send/publish/deploy/spend/merge. Mushroom classifier educational
only, never edibility decisions.
"""
import csv, hashlib, io, json, math, random, sqlite3, statistics
from pathlib import Path

GATES = {"auto_send": False, "auto_merge": False, "auto_deploy": False,
         "auto_spend": False, "network": False, "status": "awaiting_doug"}
CREDIT = "Doug overlay INTEGRATION_WITH_METAFORGE (LLM LAB + OMEGA SANTA)"

def fingerprint(rows):
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:16]

def _num(v):
    try: return float(v)
    except Exception: return None

def _prep(rows, target):
    feats = [k for k in rows[0] if k != target]
    X, y = [], []
    for r in rows:
        X.append([_num(r[f]) if _num(r[f]) is not None else float(hash(str(r[f])) % 1000)/1000 for f in feats])
        y.append(r[target])
    return feats, X, y

def _split(X, y, seed=52, frac=0.25):
    idx = list(range(len(X))); random.Random(seed).shuffle(idx)
    n = max(1, int(len(idx)*frac)) if len(idx) > 3 else 1
    te, tr = idx[:n], idx[n:] or idx[:1]
    return ([X[i] for i in tr], [y[i] for i in tr],
            [X[i] for i in te], [y[i] for i in te])

def classify(rows, target):
    """Nearest-centroid classifier, held-out accuracy."""
    feats, X, y = _prep(rows, target)
    Xtr, ytr, Xte, yte = _split(X, y)
    cents = {}
    for xi, yi in zip(Xtr, ytr):
        cents.setdefault(yi, []).append(xi)
    cents = {k: [statistics.mean(c) for c in zip(*v)] for k, v in cents.items()}
    def pred(xi):
        return min(cents, key=lambda k: sum((a-b)**2 for a, b in zip(xi, cents[k])))
    acc = sum(pred(x) == t for x, t in zip(Xte, yte)) / len(yte)
    base = max(ytr.count(c) for c in set(ytr)) / len(ytr)
    return {"task": "classify", "features": feats, "classes": sorted(map(str, cents)),
            "accuracy": round(acc, 4), "majority_baseline": round(base, 4),
            "n": len(rows), "fingerprint": fingerprint(rows)}

def regress(rows, target):
    """Ridge-ish linear regression via normal equations (small), held-out R2/MAE."""
    feats, X, yraw = _prep(rows, target)
    y = [float(v) for v in yraw]
    Xtr, ytr, Xte, yte = _split(X, y)
    d = len(feats) + 1
    A = [[1.0]+x for x in Xtr]
    # normal equations with ridge
    M = [[sum(A[r][i]*A[r][j] for r in range(len(A))) + (1e-6 if i == j else 0)
          for j in range(d)] for i in range(d)]
    b = [sum(A[r][i]*ytr[r] for r in range(len(A))) for i in range(d)]
    # gaussian elimination
    for i in range(d):
        p = max(range(i, d), key=lambda r: abs(M[r][i])); M[i], M[p] = M[p], M[i]; b[i], b[p] = b[p], b[i]
        for r in range(i+1, d):
            f = M[r][i]/M[i][i] if M[i][i] else 0
            for c in range(i, d): M[r][c] -= f*M[i][c]
            b[r] -= f*b[i]
    w = [0.0]*d
    for i in reversed(range(d)):
        w[i] = (b[i] - sum(M[i][j]*w[j] for j in range(i+1, d))) / M[i][i] if M[i][i] else 0
    preds = [w[0] + sum(wi*xi for wi, xi in zip(w[1:], x)) for x in Xte]
    mae = statistics.mean(abs(p-t) for p, t in zip(preds, yte))
    mean_y = statistics.mean(yte)
    ss = sum((t-mean_y)**2 for t in yte); r2 = 1 - sum((p-t)**2 for p, t in zip(preds, yte))/ss if ss else 0.0
    base_mae = statistics.mean(abs(statistics.mean(ytr)-t) for t in yte)
    return {"task": "regress", "features": feats, "mae": round(mae, 4),
            "baseline_mae": round(base_mae, 4), "r2": round(r2, 4),
            "n": len(rows), "fingerprint": fingerprint(rows)}

def run_lab(csv_text, target, task="classify", registry_path=None):
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    if not rows or target not in rows[0]:
        return {"ok": False, "error": "target column missing", **GATES}
    result = classify(rows, target) if task == "classify" else regress(rows, target)
    result.update({"ok": True, "module": "wave52_llm_lab", **GATES})
    if registry_path:
        con = sqlite3.connect(registry_path)
        con.execute("CREATE TABLE IF NOT EXISTS experiments (fp TEXT, task TEXT, result TEXT)")
        con.execute("INSERT INTO experiments VALUES (?,?,?)",
                    (result["fingerprint"], task, json.dumps(result)))
        con.commit(); con.close()
        result["registry"] = str(registry_path)
    result["claims"] = export_claims(result)
    return result

def export_claims(result):
    from nexus_bridge import Claim, ClaimLedger
    led = ClaimLedger()
    metric = result.get("accuracy", result.get("mae"))
    led.add(Claim(f"LLM LAB {result['task']} metric={metric} n={result['n']} "
                  f"fp={result['fingerprint']}", "reported", "wave52_llm_lab",
                  [f"dataset:{result['fingerprint']}"]))
    return led.to_dict()

def omega_package(problem):
    p = (problem or "food insecurity").strip()
    return {"module": "wave52_omega_santa", "problem": p, "offline": True,
            "decomposition": [f"who is affected by {p}", f"root causes of {p}",
                              "existing helpers", "smallest lawful first step",
                              "measure of help (person-confirmed)"],
            "hypotheses": [f"local coordination reduces {p}",
                           "graded evidence recruits helpers"],
            "measures": ["person_confirmed_helped", "claims_by_kind", "steps_completed"],
            "outreach_draft": f"Draft only, awaiting Doug: help with {p}, graded evidence attached.",
            "claims": export_claims({"task": "omega", "accuracy": None, "n": 0,
                                     "fingerprint": fingerprint([{"p": p}])}),
            **GATES}

def benchmark():
    rows = [{"x": i, "y": i*2, "label": "hi" if i > 10 else "lo"} for i in range(24)]
    c = classify(rows, "label"); r = regress(rows, "y")
    o = omega_package("food insecurity")
    return {"classify_accuracy": c["accuracy"], "baseline": c["majority_baseline"],
            "regress_mae": r["mae"], "baseline_mae": r["baseline_mae"], "r2": r["r2"],
            "omega_steps": len(o["decomposition"]),
            "honest_loss": "synthetic separable data; nearest-centroid/linear only, "
                           "no recovered LLM LAB artifacts, metrics reported not proven"}

def run(topic=None, state_dir=None):
    t = (topic or "").strip()
    if t.lower().startswith("omega"):
        return omega_package(t[5:].strip() or None)
    if t.lower().startswith("lab"):
        return {"module": "wave52_llm_lab", "benchmark": benchmark(), **GATES}
    return {"module": "wave52", "credit": CREDIT, "benchmark": benchmark(),
            "omega_example": omega_package("food insecurity")["problem"],
            "chat": "run wave52 | run lab | run omega <problem>",
            "mushroom_warning": "educational only, never edibility", **GATES}

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
