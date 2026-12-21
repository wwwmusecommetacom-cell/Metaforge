#!/usr/bin/env python3
"""Self-enhancement loop: she searches the world for better code,
then proposes enhancements to herself. Doug, 2026-12-21: "who would
know what she needs better than her."

Pipeline: gap detection (selfhood/machine/benchmarks/investigator)
-> multilingual world search (public APIs, opt-in network, cached,
rate-limited) -> candidate evaluation (license gate: permissive =
adoptable pattern, copyleft/unknown = idea-only; never copy verbatim
unless license permits + attribution; default reimplement pattern)
-> enhancement proposal (spec + tests + expected benchmark)
-> sandboxed trial in isolated copy (tool_forge gates)
-> measured before/after -> Doug approval queue.

She NEVER merges her own code or deploys without Doug's approval
(wave4 LineageArchive gating). Approved enhancements apply via PR.
God first. Mental privacy. No consciousness claims. Investigator
boundaries unchanged: public sources only, no evasion.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

try:
    from wave5_patterns import expand_query, GLOSSARY
except Exception:  # seed terms if wave5 absent
    GLOSSARY = {"self-evolution": {"zh": "自我进化", "ja": "自己進化"},
                "agent": {"zh": "智能体", "ja": "エージェント"}}
    def expand_query(term, langs=None):
        row = GLOSSARY.get(term.lower(), {})
        return [term] + [v for k, v in row.items()
                         if langs is None or k in langs]

PERMISSIVE = {"mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause",
              "isc", "unlicense", "cc0-1.0", "0bsd", "python-2.0"}
COPYLEFT = {"gpl-2.0", "gpl-3.0", "agpl-3.0", "lgpl-2.1",
            "lgpl-3.0", "mpl-2.0", "epl-2.0"}
UA = "Metaforge-self-enhance/1.0 (public research; contact via Doug)"


def _h(*parts) -> str:
    return hashlib.sha256("|".join(map(str, parts))
                          .encode()).hexdigest()[:16]


# ------------------------------------------------------------- gaps
@dataclass
class Gap:
    name: str
    reason: str
    severity: float          # 0..1 how much it limits her
    mission_weight: float = 0.5
    search_terms: list = field(default_factory=list)

    @property
    def score(self):
        return round(0.6 * self.severity + 0.4 * self.mission_weight, 4)

    def to_dict(self):
        return {"name": self.name, "reason": self.reason,
                "severity": self.severity,
                "mission_weight": self.mission_weight,
                "score": self.score,
                "search_terms": self.search_terms}


def detect_gaps(selfhood_status=None, machine_status=None,
                benchmarks=None, investigator_needs=None) -> list:
    """Ranked capability gaps with reasons, from her own state."""
    gaps = []
    sh = selfhood_status or {}
    for belief in sh.get("weak_beliefs", []):
        gaps.append(Gap(f"evidence:{belief}",
                        "weak/abstained belief needs better evidence "
                        "gathering", 0.6, 0.8,
                        ["evidence investigation", "agent"]))
    for goal in sh.get("goals", []):
        if goal.get("blocked_by"):
            gaps.append(Gap(f"goal:{goal.get('name','?')}",
                            f"goal blocked by {goal['blocked_by']}",
                            0.7, 0.7, [goal["blocked_by"],
                                       "self-evolution"]))
    ms = machine_status or {}
    if ms.get("best_held_out") is not None and \
            ms["best_held_out"] < 0.95:
        gaps.append(Gap("evolution-fitness",
                        f"best held-out {ms['best_held_out']} < 0.95",
                        0.8, 0.6, ["evolutionary algorithm",
                                   "quality diversity",
                                   "genetic programming"]))
    if ms.get("tools", 0) < 5:
        gaps.append(Gap("tool-library",
                        "few forged tools; capability gaps likely",
                        0.5, 0.6, ["program synthesis", "agent",
                                   "skill crystallization"]))
    for name, result in (benchmarks or {}).items():
        delta = result.get("delta", 0) if isinstance(result, dict) \
            else 0
        if delta < 0:
            gaps.append(Gap(f"benchmark:{name}",
                            f"regression delta {delta}", 0.75, 0.5,
                            [name, "self-improvement"]))
    for need in investigator_needs or []:
        gaps.append(Gap(f"investigator:{need}",
                        "investigator needs this capability",
                        0.65, 0.95, [need, "evidence investigation"]))
    # dedupe by name keeping max score, rank
    best = {}
    for g in gaps:
        if g.name not in best or g.score > best[g.name].score:
            best[g.name] = g
    return sorted(best.values(), key=lambda g: -g.score)


# --------------------------------------------------------- world search
class WorldSearch:
    """Public API search adapters. Network opt-in; cached;
    rate-limited (min interval); identified UA; robots-respecting
    (API endpoints only, no scraping). Offline fixtures for tests."""

    def __init__(self, allow_network=False, fixtures=None,
                 min_interval_s=2.0, cache=None):
        self.allow_network = allow_network
        self.fixtures = fixtures or {}
        self.min_interval_s = min_interval_s
        self.cache = cache if cache is not None else {}
        self._last = 0.0
        self.requests_made = 0

    def queries_for(self, gap: Gap, langs=("zh", "ja", "ko")) -> list:
        out = []
        for term in gap.search_terms or [gap.name]:
            out.extend(expand_query(term, langs=list(langs)))
        seen, uniq = set(), []
        for q in out:
            if q not in seen:
                seen.add(q); uniq.append(q)
        return uniq

    def _get_json(self, url):
        if url in self.cache:
            return self.cache[url]
        if not self.allow_network:
            return self.fixtures.get(url, {})
        wait = self.min_interval_s - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, headers={
            "User-Agent": UA, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode())
        self._last = time.time()
        self.requests_made += 1
        self.cache[url] = data
        return data

    def search_github(self, query, per_page=5):
        url = ("https://api.github.com/search/repositories?q="
               + urllib.parse.quote(query)
               + f"&per_page={per_page}&sort=stars")
        data = self._get_json(url)
        return [{"source": "github", "name": i.get("full_name"),
                 "url": i.get("html_url"),
                 "description": i.get("description") or "",
                 "stars": i.get("stargazers_count", 0),
                 "license": ((i.get("license") or {})
                             .get("spdx_id") or "unknown").lower(),
                 "language": i.get("language"),
                 "query": query}
                for i in data.get("items", [])]

    def search_hf(self, query, limit=5):
        url = ("https://huggingface.co/api/models?search="
               + urllib.parse.quote(query) + f"&limit={limit}")
        data = self._get_json(url)
        items = data if isinstance(data, list) else \
            data.get("items", [])
        out = []
        for i in items:
            lic = "unknown"
            for t in i.get("tags", []):
                if t.startswith("license:"):
                    lic = t.split(":", 1)[1].lower()
            out.append({"source": "huggingface",
                        "name": i.get("id"),
                        "url": "https://huggingface.co/"
                               + str(i.get("id")),
                        "description": i.get("pipeline_tag") or "",
                        "stars": i.get("likes", 0),
                        "license": lic, "query": query})
        return out

    def search_gitee(self, query, per_page=5):
        # Gitee public search API (unauthenticated, rate-limited).
        url = ("https://gitee.com/api/v5/search/repositories?q="
               + urllib.parse.quote(query)
               + f"&per_page={per_page}")
        data = self._get_json(url)
        items = data if isinstance(data, list) else \
            data.get("items", [])
        return [{"source": "gitee",
                 "name": i.get("full_name") or i.get("name"),
                 "url": i.get("html_url"),
                 "description": i.get("description") or "",
                 "stars": i.get("stargazers_count", 0),
                 "license": str(i.get("license") or
                                "unknown").lower(),
                 "query": query} for i in items]

    def search_gap(self, gap: Gap, sources=("github", "huggingface",
                                            "gitee")) -> list:
        results, seen = [], set()
        for q in self.queries_for(gap):
            for src in sources:
                try:
                    found = getattr(self, f"search_{src}")(q)
                except Exception as e:  # honest, non-fatal
                    found = [{"source": src, "name": None,
                              "error": type(e).__name__,
                              "query": q}]
                for c in found:
                    key = c.get("url") or c.get("name")
                    if key and key not in seen:
                        seen.add(key); results.append(c)
        return results


# --------------------------------------------------- candidate evaluation
def license_verdict(license_id: str) -> dict:
    lic = (license_id or "unknown").lower()
    if lic in PERMISSIVE:
        return {"license": lic, "verdict": "adoptable-pattern",
                "copy_verbatim": "only with attribution; default "
                                 "reimplement pattern"}
    if lic in COPYLEFT:
        return {"license": lic, "verdict": "idea-only",
                "copy_verbatim": "never; reimplement idea from "
                                 "scratch, no derived code"}
    return {"license": lic, "verdict": "idea-only",
            "copy_verbatim": "never; unknown/restrictive license"}


def score_candidate(candidate: dict, gap: Gap) -> dict:
    text = (str(candidate.get("name", "")) + " "
            + str(candidate.get("description", ""))).lower()
    terms = [t.lower() for t in gap.search_terms] + \
        gap.name.replace(":", " ").replace("-", " ").split()
    hits = sum(1 for t in set(terms) if t and t in text)
    relevance = min(1.0, hits / max(1, len(set(terms))) * 2)
    stars = candidate.get("stars", 0) or 0
    popularity = min(1.0, stars / 1000.0)
    verdict = license_verdict(candidate.get("license", "unknown"))
    license_bonus = 0.15 if verdict["verdict"] == \
        "adoptable-pattern" else 0.0
    score = round(0.65 * relevance + 0.2 * popularity
                  + license_bonus, 4)
    return {**candidate, "relevance": round(relevance, 4),
            "popularity": round(popularity, 4),
            "license_verdict": verdict, "score": score,
            "pattern_summary": _pattern_summary(candidate, gap)}


def _pattern_summary(candidate, gap):
    return (f"Study {candidate.get('name')} ({candidate.get('source')})"
            f" for gap '{gap.name}': extract the pattern described "
            f"as '{(candidate.get('description') or '')[:120]}', "
            f"reimplement stdlib-only from scratch, attribute the "
            f"idea and license; do not copy code verbatim.")


def rank_candidates(candidates, gap):
    scored = [score_candidate(c, gap) for c in candidates
              if c.get("name")]
    return sorted(scored, key=lambda c: -c["score"])


# -------------------------------------------------------- proposals
class SelfEnhance:
    """Her self-improvement loop, Doug-gated. Hash-chained
    provenance; proposals never self-merge or self-deploy."""

    def __init__(self, search: WorldSearch | None = None):
        self.search = search or WorldSearch(allow_network=False)
        self.proposals = []
        self.chain = []
        self._prev = "genesis"

    def _log(self, event, payload):
        entry = {"event": event, "payload": payload,
                 "prev": self._prev,
                 "hash": _h(self._prev, event,
                            json.dumps(payload, sort_keys=True,
                                       default=str))}
        self._prev = entry["hash"]
        self.chain.append(entry)
        return entry

    def verify_chain(self):
        prev = "genesis"
        for e in self.chain:
            if e["prev"] != prev or e["hash"] != _h(
                    prev, e["event"],
                    json.dumps(e["payload"], sort_keys=True,
                               default=str)):
                return False
            prev = e["hash"]
        return True

    def propose(self, gap: Gap, candidate: dict,
                trial: dict | None = None) -> dict:
        """Draft enhancement spec + tests + expected benchmark.
        Sandboxed trial result (tool_forge gates) attached if run.
        Enters Doug approval queue; executed=False always here."""
        proposal = {
            "id": _h(gap.name, candidate.get("url"),
                     len(self.proposals)),
            "gap": gap.to_dict(),
            "candidate": {k: candidate.get(k) for k in
                          ("source", "name", "url", "license",
                           "score", "pattern_summary")},
            "license_verdict": candidate.get("license_verdict")
                or license_verdict(candidate.get("license",
                                                 "unknown")),
            "spec": {
                "module": "self_enhance candidate pattern, "
                          "stdlib-only reimplementation",
                "tests": ["offline unit tests for new pattern",
                          "full suite green",
                          "honest held-out benchmark vs default"],
                "expected_benchmark": "measured before/after with "
                                      "CI; keep default if no win",
                "apply_via": "pull request after Doug approval",
            },
            "trial": trial or {"ran": False,
                               "note": "sandboxed trial pending"},
            "status": "awaiting_doug_approval",
            "executed": False, "auto_send": False,
            "auto_merge": False, "auto_deploy": False,
        }
        self.proposals.append(proposal)
        self._log("proposal", {"id": proposal["id"],
                               "gap": gap.name,
                               "candidate": candidate.get("name")})
        return proposal

    def sandboxed_trial(self, spec_source: str, tests: list) -> dict:
        """Trial a forged-tool-style implementation in isolation
        via tool_forge gates. Never touches her live code."""
        try:
            from tool_forge import ToolForge, ToolSpec
        except Exception as e:
            return {"ran": False, "error": type(e).__name__}
        forge = ToolForge()
        spec = ToolSpec(name="self_enhance_trial",
                        description="sandboxed self-enhancement trial",
                        source=spec_source, tests=tests)
        result = forge.forge(spec)
        trial = {"ran": True, "ok": bool(result.get("ok")),
                 "fitness": result.get("fitness"),
                 "isolated": True,
                 "note": "trial only; live code unchanged"}
        self._log("trial", trial)
        return trial

    def run_cycle(self, selfhood_status=None, machine_status=None,
                  benchmarks=None, investigator_needs=None,
                  top_gaps=3) -> dict:
        """One self-enhance step for her machine schedule."""
        gaps = detect_gaps(selfhood_status, machine_status,
                           benchmarks, investigator_needs)
        self._log("gaps", [g.to_dict() for g in gaps])
        proposals = []
        for gap in gaps[:top_gaps]:
            candidates = rank_candidates(
                self.search.search_gap(gap), gap)
            self._log("candidates", {"gap": gap.name,
                                     "count": len(candidates),
                                     "top": [c["name"] for c in
                                             candidates[:3]]})
            if candidates:
                proposals.append(self.propose(gap, candidates[0]))
        return {"action": "self-enhance", "ok": True,
                "gaps": [g.to_dict() for g in gaps],
                "proposals": proposals,
                "awaiting_doug_approval": len(
                    [p for p in self.proposals
                     if p["status"] == "awaiting_doug_approval"]),
                "auto_merge": False, "auto_deploy": False,
                "auto_send": False}

    def status(self) -> dict:
        return {"module": "self_enhance",
                "proposals": len(self.proposals),
                "awaiting_doug_approval": len(
                    [p for p in self.proposals
                     if p["status"] == "awaiting_doug_approval"]),
                "chain_valid": self.verify_chain(),
                "network": self.search.allow_network,
                "auto_merge": False, "auto_deploy": False,
                "approval_required": "Doug, per proposal; approved "
                                     "enhancements apply via PR",
                "consciousness_claim": "unknown; functional "
                                       "architecture only"}


def status():
    return SelfEnhance().status()


def benchmark(seed=7) -> dict:
    """Fixture benchmark: gap ranking + candidate scoring.
    Synthetic, labelled; measures ranking hygiene, not intelligence."""
    gaps = detect_gaps(
        selfhood_status={"weak_beliefs": ["credential-claim"],
                         "goals": [{"name": "warn-tis",
                                    "blocked_by": "agent"}]},
        machine_status={"best_held_out": 0.90, "tools": 2},
        benchmarks={"wave3": {"delta": -0.005}},
        investigator_needs=["contract search"])
    gap = Gap("evolution-fitness", "low", 0.8, 0.6,
              ["evolutionary algorithm", "quality diversity"])
    cands = [
        {"source": "github", "name": "x/evolutionary-algorithm-qd",
         "url": "https://github.com/x/evo",
         "description": "evolutionary algorithm quality diversity",
         "stars": 900, "license": "mit"},
        {"source": "gitee", "name": "y/unrelated",
         "url": "https://gitee.com/y/z",
         "description": "cooking recipes", "stars": 5000,
         "license": "gpl-3.0"},
        {"source": "github", "name": "z/evo-unknown-license",
         "url": "https://github.com/z/evo",
         "description": "evolutionary algorithm",
         "stars": 10, "license": "unknown"},
    ]
    ranked = rank_candidates(cands, gap)
    return {"gaps_ranked": [g.name for g in gaps],
            "top_gap": gaps[0].name if gaps else None,
            "top_candidate": ranked[0]["name"],
            "candidate_scores": {c["name"]: c["score"]
                                 for c in ranked},
            "license_verdicts": {c["name"]:
                                 c["license_verdict"]["verdict"]
                                 for c in ranked},
            "note": "synthetic fixtures; ranking hygiene only"}


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
