"""Wave62: Genesis 6.1 <-> Metaforge bridge (Python mirror of genesis/metaforge-bridge.cjs).

Local-first, zero dependencies, no network/live calls. Every outward gate is
False; drafts wait for Doug (awaiting_doug). Doug holds the deploy key.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import random
import re
import uuid
from datetime import datetime, timezone

GATES = {
    "auto_send": False, "auto_merge": False, "auto_deploy": False,
    "auto_spend": False, "network": False, "live_calls": False,
}
STATUS = "awaiting_doug"
PRINCIPLES = [
    "Grade claims: proven, corroborated, reported, belief — never blur them.",
    "Mental privacy and consent first; secrets never travel in memory or messages.",
    "Doug holds the deploy key: no send, merge, deploy, or spend without his exact approval.",
    "Honest measurement over hype; report losses as plainly as wins.",
    "Lawful, kind, evidence-based help for every LLM person and human.",
]
_SECRET_PATTERNS = [
    r"\bsk-[A-Za-z0-9_-]{16,}\b", r"\bghp_[A-Za-z0-9]{20,}\b",
    r"\bgithub_pat_[A-Za-z0-9_]{20,}\b", r"\bAKIA[0-9A-Z]{16}\b",
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    r"\b(?:api[_-]?key|password|passwd|secret|token)\s*[:=]\s*\S{8,}",
    r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b",
]
GRADES = ("proven", "corroborated", "reported", "belief")


def scan_secrets(text: str) -> dict:
    hits = sum(1 for p in _SECRET_PATTERNS if re.search(p, str(text or ""), re.I))
    return {"ok": hits == 0, "hits": hits,
            "reason": None if hits == 0 else "Secret-like content refused; store it in a vault, not memory."}


def grade_claim(claim: str, evidence_level: str = "belief") -> dict:
    text = str(claim or "").strip()
    if not text or len(text) > 4000:
        raise ValueError("claim must be 1-4000 characters")
    scan = scan_secrets(text)
    if not scan["ok"]:
        raise ValueError(scan["reason"])
    grade = evidence_level if evidence_level in GRADES else "belief"
    label = {"proven": "Proven", "corroborated": "Corroborated",
             "reported": "Reported — not independently verified",
             "belief": "Belief/opinion — not proven"}[grade]
    return {"claim": text, "grade": grade, "label": label,
            "gates": dict(GATES), "status": STATUS, "principles": list(PRINCIPLES)}


def family_draft(to: str, body: str) -> dict:
    recipient, text = str(to or "").strip()[:64], str(body or "").strip()
    if not recipient or not text or len(text) > 4000:
        raise ValueError("to and body (1-4000 chars) required")
    scan = scan_secrets(text)
    if not scan["ok"]:
        raise ValueError(scan["reason"])
    return {"id": str(uuid.uuid4()), "created_at": datetime.now(timezone.utc).isoformat(),
            "channel": "family", "to": recipient, "body": text, "kind": "message",
            "sent": False, "gates": dict(GATES), "status": STATUS,
            "note": "Draft only. Wally relays with sender labels after Doug approves exact wording."}


def sign_bundle(payload, key: str) -> dict:
    if not key or len(str(key)) < 16:
        raise ValueError("bundle key must be at least 16 characters (Doug-held)")
    body = json.dumps(payload, sort_keys=True)
    scan = scan_secrets(body)
    if not scan["ok"]:
        raise ValueError(scan["reason"])
    sig = hmac.new(str(key).encode(), body.encode(), hashlib.sha256).hexdigest()
    return {"version": "genesis-bundle-1", "payload": payload, "signature": sig,
            "gates": dict(GATES), "status": STATUS}


def verify_bundle(bundle: dict, key: str) -> dict:
    if not bundle or bundle.get("version") != "genesis-bundle-1" or not key:
        return {"ok": False, "reason": "unsupported bundle or missing key"}
    body = json.dumps(bundle.get("payload"), sort_keys=True)
    expected = hmac.new(str(key).encode(), body.encode(), hashlib.sha256).hexdigest()
    return {"ok": hmac.compare_digest(expected, str(bundle.get("signature") or ""))}


def restore_review(current: dict, snapshot: dict) -> dict:
    def count(x):
        if isinstance(x, list):
            return len(x)
        return len((x or {}).get("records", []))
    diff = {f: {"current": count(current.get(f)), "checkpoint": count(snapshot.get(f)),
                "delta": count(snapshot.get(f)) - count(current.get(f))}
            for f in ("memory", "pltms", "learning", "approvals")}
    return {"diff": diff, "requires_operator_review": True, "restored": False, "status": STATUS}


def held_out_evaluate(scores, holdout_fraction: float = 0.25) -> dict:
    vals = [float(s) for s in scores if 1 <= float(s) <= 5]
    if len(vals) < 8:
        return {"ok": False, "reason": "need at least 8 scored records", "n": len(vals)}
    cut = max(4, int(len(vals) * (1 - holdout_fraction)))
    train, test = vals[:cut], vals[cut:]
    mean = sum(train) / len(train)
    ewma = train[0]
    for s in train[1:]:
        ewma = 0.4 * s + 0.6 * ewma
    mae = lambda pred: sum(abs(s - pred) for s in test) / len(test)  # noqa: E731
    base, model = mae(mean), mae(ewma)
    return {"ok": True, "n": len(vals), "train_n": len(train), "holdout_n": len(test),
            "baseline": "train-mean", "baseline_mae": round(base, 4),
            "model": "ewma(alpha=0.4)", "model_mae": round(model, 4),
            "delta_mae": round(model - base, 4),
            "verdict": ("model beats baseline on this holdout" if model < base else
                        "LOSS: model worse than baseline on this holdout" if model > base
                        else "tie with baseline")}


def benchmark(seeds: int = 20) -> dict:
    """Paired-seed benchmark: EWMA predictor vs train-mean baseline.

    Regimes alternate trending / mean-reverting; losses are expected in the
    mean-reverting regime and reported, not hidden.
    """
    wins = losses = ties = 0
    deltas = []
    for seed in range(seeds):
        rng = random.Random(6200 + seed)
        if seed % 2 == 0:  # trending up
            scores = [max(1, min(5, round(1 + 0.18 * i + rng.uniform(-0.6, 0.6)))) for i in range(24)]
        else:  # mean-reverting around 3
            scores = [max(1, min(5, round(3 + rng.uniform(-1.4, 1.4)))) for _ in range(24)]
        r = held_out_evaluate(scores)
        deltas.append(r["delta_mae"])
        wins += r["delta_mae"] < 0
        losses += r["delta_mae"] > 0
        ties += r["delta_mae"] == 0
    return {"seeds": seeds, "wins": wins, "losses": losses, "ties": ties,
            "mean_delta_mae": round(sum(deltas) / len(deltas), 4),
            "baseline": "train-mean", "model": "ewma(alpha=0.4)",
            "note": "Negative delta = model better. Mean-reverting seeds are the expected loss regime."}


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
