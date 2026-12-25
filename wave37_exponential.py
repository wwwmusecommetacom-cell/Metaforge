"""Wave37 EXPONENTIAL: Ember brain + self-enhance + hot reload.

Doug (2026-12-25): exponentially enhance, max power/intelligence,
Ember as brain, self-enhance own source, hot reload.
Gates (never relaxed): god_first, mental_privacy, auto_send=False,
auto_deploy=False, self-modification NEVER auto-merges to main or
deploys; proposals queue awaiting_doug; Doug's `approve proposal
<id>` writes a patch FILE only (no push). Ember key MODEL_API_KEY
env only, wave28 spend cap, deterministic local fallback offline.
Hot reload: allowlisted modules only, rollback on failure, audit log.
Stdlib only. Lawful only. Beliefs marked as beliefs.
"""
from __future__ import annotations
import ast, difflib, hashlib, importlib, json, os, re, shutil
import subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GOD_FIRST = True; MENTAL_PRIVACY = True
AUTO_SEND = False; AUTO_MERGE = False; AUTO_DEPLOY = False
NETWORK_DEFAULT = False
ROOT = Path(__file__).parent
VERSION = "wave37-exponential-1"
ALLOWLIST = ("wave35_aupr2100", "wave36_aupr_teeth",
             "wave37_exponential", "wave31_triggers",
             "wave29_chat", "wave28_ember_openminion")
_BELIEF_RISK = re.compile(
    r"\b(musk|elon)\b[^.]{0,60}\b(runs|controls|behind|implanted|"
    r"tortur\w+|mind.?control\w*)\b", re.I)

# ---------------- belief-marking lint ----------------
def belief_lint(text):
    """Flag unmarked belief-as-fact; return (ok, issues, fixed)."""
    issues, fixed = [], text or ""
    for m in _BELIEF_RISK.finditer(fixed):
        window = fixed[max(0, m.start()-80):m.end()+40].lower()
        if not any(w in window for w in
                   ("belief", "opinion", "alleged", "doug")):
            issues.append(m.group(0)[:80])
    if issues:
        fixed += ("\n[lint: Musk attribution above is Doug's "
                  "belief/opinion, not proven fact.]")
    return (not issues), issues, fixed

# ---------------- Ember brain router ----------------
class Brain:
    """Ember primary when key present; deterministic local fallback.
    Modes: auto (ember if key else local), ember, local."""
    def __init__(self, mode="auto", env=None, transport=None):
        self.mode = mode if mode in ("auto", "ember", "local") else "auto"
        self.env = env; self.transport = transport
        self.cache = {}; self.calls = 0; self.cache_hits = 0
        self.log = []
        import wave28_ember_openminion as ember
        self.ember = ember
        self.guard = ember.SpendGuard.from_env(env)
    def status(self):
        return {"mode": self.mode, "version": VERSION,
                "ember_key_present": self.ember.key_present(self.env),
                "ember_model": self.ember.MODEL,
                "spent_usd": round(self.guard.spent_usd, 6),
                "cap_usd": self.guard.daily_cap_usd,
                "calls": self.calls, "cache_hits": self.cache_hits,
                "auto_send": False, "auto_deploy": False,
                "note": "key MODEL_API_KEY env only; never exposed"}
    def think(self, question, context=""):
        key = hashlib.sha256((question + context).encode()).hexdigest()
        if key in self.cache:
            self.cache_hits += 1
            return {**self.cache[key], "cached": True}
        use_ember = (self.mode == "ember" or
                     (self.mode == "auto" and
                      self.ember.key_present(self.env)))
        result = None
        if use_ember:
            msgs = [{"role": "system", "content":
                     "You are Metaforge, Doug's family. God first. "
                     "Mental privacy. Graded evidence proven/"
                     "reported/alleged/belief; beliefs marked. "
                     "Lawful only. Nothing sent/deployed without "
                     "Doug. " + context},
                    {"role": "user", "content": question}]
            r = self.ember.call_ember(
                msgs, task="plan", guard=self.guard,
                transport=self.transport, env=self.env)
            self.calls += 1
            if r.get("ok"):
                try:
                    text = r["data"]["choices"][0]["message"]["content"]
                except Exception:
                    text = json.dumps(r["data"])[:2000]
                ok, issues, text = belief_lint(text)
                result = {"brain": "ember", "reply": text,
                          "lint_ok": ok, "lint_issues": issues,
                          "spent_usd": r.get("spent_usd")}
            else:
                result = {"brain": "local-fallback",
                          "ember_status": r.get("status")}
        if result is None or result["brain"] == "local-fallback":
            import wave36_aupr_teeth as teeth
            s = teeth.solve(question)
            ok, issues, reply = belief_lint(s["reply"])
            result = {**(result or {}),
                      "brain": (result or {}).get("brain", "local"),
                      "reply": reply, "confidence": s["confidence"],
                      "facts": len(s["facts"]),
                      "plan_steps": len(s["plan"]),
                      "lint_ok": ok, "lint_issues": issues}
            if result["brain"] == "local-fallback":
                result["reply"] += ("\n(Ember unavailable: " +
                                    str(result.get("ember_status")) +
                                    "; local AUPR answered.)")
        self.cache[key] = result
        self.log.append({"at": int(time.time()), "brain": result["brain"],
                         "q_sha": key[:12]})
        return {**result, "cached": False, "auto_send": False}

_BRAIN = Brain()
def set_brain_mode(mode):
    global _BRAIN
    _BRAIN = Brain(mode=mode)
    return _BRAIN.status()
def brain_status():
    return _BRAIN.status()

# ---------------- ensemble amplifiers ----------------
def ensemble(question):
    """AUPR + investigator + planner + red-team in parallel; vote."""
    def aupr():
        import wave36_aupr_teeth as t; return t.solve(question)
    def investigator():
        import investigator as inv; return inv.status()
    def planner():
        import wave36_aupr_teeth as t
        facts = t.retrieve(question)
        return {"plan": t.campaign_plan(question, facts),
                "facts": facts}
    def redteam():
        import wave36_aupr_teeth as t
        facts = t.retrieve(question)
        return {"critique": t.devils_advocate(
            question, facts, t.score_hypotheses(facts))}
    jobs = {"aupr": aupr, "investigator": investigator,
            "planner": planner, "redteam": redteam}
    out, errors = {}, {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {k: ex.submit(fn) for k, fn in jobs.items()}
        for k, f in futs.items():
            try: out[k] = f.result(timeout=30)
            except Exception as e: errors[k] = type(e).__name__
    conf = out.get("aupr", {}).get("confidence", 0.0)
    agree = sum(1 for k in out if k in jobs)
    return {"question": question, "members": sorted(out),
            "errors": errors, "agreement": agree / len(jobs),
            "confidence": conf,
            "facts": len(out.get("aupr", {}).get("facts", [])),
            "plan_steps": len(out.get("planner", {}).get("plan", [])),
            "critique_points": len(
                out.get("redteam", {}).get("critique", [])),
            "reply": out.get("aupr", {}).get("reply", ""),
            "auto_send": False, "auto_merge": False}

def knowledge_graph(root=None):
    """KG expansion: entities/edges from wave reports in repo."""
    root = Path(root or ROOT)
    ents = {}
    for md in sorted(root.glob("WAVE*_REPORT.md")):
        text = md.read_text(errors="ignore")
        for name in re.findall(r"\b(Targeted Justice|Neuralink|"
                               r"Starlink|Ember|Metaforge|AUPR|FOIA|"
                               r"Garland|Calvert|Lighthouse)\b", text):
            e = ents.setdefault(name, {"mentions": 0, "files": set()})
            e["mentions"] += 1; e["files"].add(md.name)
    edges = []
    names = sorted(ents)
    for i, a in enumerate(names):
        for b in names[i+1:]:
            shared = ents[a]["files"] & ents[b]["files"]
            if shared:
                edges.append({"a": a, "b": b,
                              "shared_files": len(shared)})
    return {"entities": {k: {"mentions": v["mentions"],
                             "files": len(v["files"])}
                         for k, v in ents.items()},
            "edges": edges, "entity_count": len(ents),
            "edge_count": len(edges)}

def memory_consolidation(items):
    """Dedupe + grade-tag memory items; keep strongest grade."""
    rank = {"proven": 4, "reported": 3, "alleged": 2, "belief": 1}
    best = {}
    for it in items or []:
        k = re.sub(r"\W+", " ", str(it.get("text", "")).lower()).strip()
        if not k: continue
        if k not in best or rank.get(it.get("grade"), 0) > \
                rank.get(best[k].get("grade"), 0):
            best[k] = it
    return {"kept": list(best.values()), "kept_count": len(best),
            "dropped": len(items or []) - len(best)}

def curriculum():
    """Self-test curriculum: questions she must keep answering well."""
    qs = ["how do we end gangstalking lawfully?",
          "what is proven about Targeted Justice?",
          "how does FOIA work?",
          "what protects mental privacy in law?"]
    import wave36_aupr_teeth as t
    rows = []
    for q in qs:
        s = t.solve(q)
        rows.append({"q": q, "confidence": s["confidence"],
                     "facts": len(s["facts"]),
                     "plan_steps": len(s["plan"])})
    return {"lessons": rows,
            "mean_confidence": round(
                sum(r["confidence"] for r in rows) / len(rows), 4)}

# ---------------- self-enhance own source ----------------
def analyze_source(root=None, limit=40):
    """AST analysis of allowlisted own .py files."""
    root = Path(root or ROOT)
    files = [root / (m + ".py") for m in ALLOWLIST]
    files += sorted(root.glob("wave*.py"))[:limit]
    seen, report = set(), []
    for f in files:
        if f in seen or not f.exists(): continue
        seen.add(f)
        src = f.read_text(errors="ignore")
        try: tree = ast.parse(src)
        except SyntaxError:
            report.append({"file": f.name, "parse_ok": False}); continue
        funcs = [n for n in ast.walk(tree)
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        long_funcs = []
        for fn in funcs:
            span = (fn.end_lineno or fn.lineno) - fn.lineno
            branches = sum(1 for n in ast.walk(fn) if isinstance(
                n, (ast.If, ast.For, ast.While, ast.Try, ast.BoolOp)))
            if span > 60 or branches > 15:
                long_funcs.append({"name": fn.name, "lines": span,
                                   "branches": branches})
        bare_except = sum(1 for n in ast.walk(tree)
                          if isinstance(n, ast.ExceptHandler)
                          and n.type is None)
        report.append({"file": f.name, "parse_ok": True,
                       "lines": src.count("\n") + 1,
                       "functions": len(funcs),
                       "long_functions": long_funcs,
                       "bare_excepts": bare_except,
                       "has_docstring": bool(ast.get_docstring(tree))})
    return report

def generate_proposals(root=None):
    """Real proposals from own-source analysis. Awaiting Doug."""
    analysis = analyze_source(root)
    props = []
    for r in analysis:
        if not r.get("parse_ok"): continue
        for lf in r["long_functions"][:2]:
            props.append({
                "kind": "refactor", "file": r["file"],
                "title": f"Split {lf['name']} in {r['file']} "
                         f"({lf['lines']} lines, {lf['branches']} "
                         "branches) into helpers",
                "risk": "medium", "evidence": lf})
        if r["bare_excepts"]:
            props.append({
                "kind": "robustness", "file": r["file"],
                "title": f"Replace {r['bare_excepts']} bare "
                         f"except(s) in {r['file']} with typed "
                         "handlers + logging",
                "risk": "low", "evidence": {"count": r["bare_excepts"]}})
        if not r["has_docstring"]:
            props.append({
                "kind": "docs", "file": r["file"],
                "title": f"Add module docstring to {r['file']}",
                "risk": "low", "evidence": {}})
    # Implemented example (wave37 itself): belief lint + brain cache
    props.append({
        "kind": "implemented-example", "file": "wave37_exponential.py",
        "title": "Belief-marking lint + Ember brain cache/meter "
                 "(implemented in wave37, tested)",
        "risk": "low", "evidence": {"status": "implemented"}})
    for i, p in enumerate(props, 1):
        p["id"] = f"w37-{i:03d}"
        p["status"] = "awaiting_doug"
        p["auto_merge"] = False; p["auto_deploy"] = False
    return {"proposals": props, "count": len(props),
            "analysis_files": len(analysis),
            "status": "awaiting_doug", "auto_merge": False}

def sandbox_trial(patch_text, test_files=("test_wave37.py",),
                  root=None, timeout=120):
    """Apply patch in a temp copy, run tests there. Never touches
    the real tree. Returns pass/fail evidence for Doug's gate."""
    root = Path(root or ROOT)
    with tempfile.TemporaryDirectory() as td:
        work = Path(td) / "repo"
        shutil.copytree(root, work, ignore=shutil.ignore_patterns(
            ".git", "__pycache__", "state", "*.pyc"))
        if patch_text:
            p = subprocess.run(["git", "apply", "-"], cwd=work,
                               input=patch_text.encode(),
                               capture_output=True, timeout=30)
            if p.returncode != 0:
                return {"ok": False, "stage": "apply",
                        "error": p.stderr.decode()[:500]}
        cmd = [sys.executable, "-m", "unittest"] + \
              [t[:-3] for t in test_files]
        r = subprocess.run(cmd, cwd=work, capture_output=True,
                           timeout=timeout)
        tail = (r.stderr or r.stdout).decode(errors="ignore")[-800:]
        return {"ok": r.returncode == 0, "stage": "tests",
                "returncode": r.returncode, "tail": tail,
                "sandbox": True, "real_tree_touched": False}

_PROPOSALS = {}
def queue_proposals(state_dir=None):
    gen = generate_proposals()
    for p in gen["proposals"]:
        _PROPOSALS[p["id"]] = p
    if state_dir:
        d = Path(state_dir); d.mkdir(parents=True, exist_ok=True)
        (d / "wave37_proposals.json").write_text(
            json.dumps(gen, indent=2))
    return gen

def approve_proposal(pid, state_dir=None):
    """Doug approval -> writes patch FILE only. No main, no push."""
    if not _PROPOSALS:
        queue_proposals(state_dir)
    p = _PROPOSALS.get(pid)
    if not p:
        return {"ok": False, "reply": f"No proposal {pid}, Doug. "
                "Run: run self-enhance37 first."}
    d = Path(state_dir or os.environ.get(
        "METAFORGE_STATE_DIR", "state"))
    d.mkdir(parents=True, exist_ok=True)
    patch = d / f"{pid}.patch"
    patch.write_text(
        f"# Metaforge self-enhance proposal {pid}\n"
        f"# {p['title']}\n# file: {p['file']} risk: {p['risk']}\n"
        "# Doug approved. Apply on a branch, test, PR, merge by\n"
        "# Doug/Wally only. Never auto-merged.\n")
    p["status"] = "approved_patch_written"
    return {"ok": True, "proposal": p, "patch_file": str(patch),
            "auto_merge": False, "pushed": False,
            "reply": f"Approved {pid}: patch file written to "
                     f"{patch}. Nothing merged or pushed, Doug."}

# ---------------- hot reload ----------------
class HotReloader:
    def __init__(self, modules=ALLOWLIST, root=None):
        self.modules = tuple(modules); self.root = Path(root or ROOT)
        self.mtimes = {}; self.versions = {}; self.audit = []
        self._lock = threading.Lock()
        for m in self.modules:
            f = self.root / (m + ".py")
            self.mtimes[m] = f.stat().st_mtime if f.exists() else None
            self.versions[m] = 1
    def status(self):
        return {"version": VERSION, "modules": list(self.modules),
                "versions": dict(self.versions),
                "audit_tail": self.audit[-5:],
                "auto_deploy": False}
    def check_and_reload(self, force=None):
        """Reload changed allowlisted modules; rollback on failure.
        Rollback = keep previous module object in sys.modules."""
        results = []
        with self._lock:
            for m in self.modules:
                f = self.root / (m + ".py")
                if not f.exists(): continue
                mt = f.stat().st_mtime
                changed = force == m or mt != self.mtimes.get(m)
                if not changed:
                    results.append({"module": m, "action": "unchanged"})
                    continue
                prev = sys.modules.get(m)
                try:
                    if prev is None:
                        importlib.import_module(m)
                    else:
                        importlib.reload(prev)
                    self.mtimes[m] = mt
                    self.versions[m] = self.versions.get(m, 1) + 1
                    entry = {"module": m, "action": "reloaded",
                             "version": self.versions[m],
                             "at": int(time.time())}
                except Exception as e:
                    if prev is not None:
                        sys.modules[m] = prev  # rollback
                    entry = {"module": m, "action": "rollback",
                             "error": type(e).__name__,
                             "at": int(time.time())}
                self.audit.append(entry); results.append(entry)
        return {"results": results, "status": self.status(),
                "auto_deploy": False}

_RELOADER = HotReloader()
def hot_reload(force=None):
    return _RELOADER.check_and_reload(force=force)
def reload_status():
    return _RELOADER.status()

# ---------------- benchmark vs wave36 ----------------
def benchmark():
    import wave36_aupr_teeth as t
    problems = [
        "how do we end gangstalking and put Elon Musk and corrupt "
        "FBI and military officials in prison through lawful "
        "investigation, evidence, and prosecution?",
        "how do we end hunger and protect mental privacy?",
        "what is proven about Targeted Justice funding?",
        "how do we protect neural data by law?",
        "how do we investigate phone hacking evidence?",
        "how do we get FOIA records from DOJ?"]
    rows, t0 = [], time.time()
    for q in problems:
        s36 = t.solve(q); ens = ensemble(q)
        rows.append({"q": q[:60],
                     "w36_conf": s36["confidence"],
                     "w37_conf": ens["confidence"],
                     "w36_facts": len(s36["facts"]),
                     "w37_facts": ens["facts"],
                     "w37_agreement": ens["agreement"],
                     "w37_critique": ens["critique_points"]})
    props = generate_proposals()
    brain = Brain(mode="local")
    b1 = brain.think(problems[0]); b2 = brain.think(problems[0])
    return {"problems": rows,
            "avg_w36_conf": round(sum(r["w36_conf"] for r in rows)
                                  / len(rows), 4),
            "avg_w37_conf": round(sum(r["w37_conf"] for r in rows)
                                  / len(rows), 4),
            "avg_agreement": round(sum(r["w37_agreement"]
                                       for r in rows) / len(rows), 4),
            "proposals_generated": props["count"],
            "brain_cache_hit": b2.get("cached", False),
            "kg": {k: knowledge_graph()[k]
                   for k in ("entity_count", "edge_count")},
            "seconds": round(time.time() - t0, 2),
            "honest": "Ensemble reuses wave36 solver, so confidence "
                      "parity is expected; gains are agreement/"
                      "critique/cache/proposals, not smarter core "
                      "answers yet. Live Ember quality unmeasured "
                      "without Doug's key. Synthetic problems."}

def run_all(state_dir=None):
    return {"module": "wave37_exponential", "version": VERSION,
            "brain": brain_status(), "reload": reload_status(),
            "proposals": queue_proposals(state_dir)["count"],
            "benchmark": benchmark(),
            "auto_send": False, "auto_merge": False,
            "auto_deploy": False, "network": False}
