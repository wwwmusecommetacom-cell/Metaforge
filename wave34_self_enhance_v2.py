#!/usr/bin/env python3
"""Wave34: Doug's pasted self_enhance v2 WorldSearch, integrated as-is
in structure/features, with safety fixes only:
- network OFF by default and actually gated (pasted search_gap called
  APIs even when allow_network=False; now fixtures/offline unless Doug
  explicitly enables network)
- threading.RLock (pasted Lock deadlocked in propose/run_cycle)
- no repeated search_gap calls for metrics
- proposals always awaiting_doug_approval, auto_merge/send/deploy False
God first. Mental privacy. License gate: permissive=adoptable pattern
with attribution/reimplement, copyleft/unknown=idea-only, never verbatim.
"""
from __future__ import annotations
import hashlib, json, logging, math, sqlite3, statistics, threading, time
import urllib.parse, urllib.request
from abc import ABC, abstractmethod
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger("Metaforge")
PERMISSIVE = {"mit","apache-2.0","bsd-2-clause","bsd-3-clause","isc",
              "unlicense","cc0-1.0","0bsd","python-2.0"}
COPYLEFT = {"gpl-2.0","gpl-3.0","agpl-3.0","lgpl-2.1","lgpl-3.0",
            "mpl-2.0","epl-2.0"}
UA = "Metaforge-self-enhance/2.0 (public research; contact via Doug)"
MAX_WORKERS = 4; CACHE_EXPIRY_SECONDS = 3600; RATE_LIMIT_WINDOW = 2.0
try:
    from wave5_patterns import expand_query, GLOSSARY
except Exception:
    GLOSSARY = {"self-evolution":{"zh":"自我进化","ja":"自己進化","ko":"자기 진화"},
      "agent":{"zh":"智能体","ja":"エージェント","ko":"에이전트"},
      "program synthesis":{"zh":"程序合成","ja":"プログラム合成","ko":"프로그램 합성"},
      "code generation":{"zh":"代码生成","ja":"コード生成","ko":"코드 생성"}}
    def expand_query(term, langs=None):
        row = GLOSSARY.get(term.lower(), {})
        return [term] + [v for k,v in row.items() if langs is None or k in langs]

def _h(*parts): return hashlib.sha256("|".join(map(str,parts)).encode()).hexdigest()[:16]

@dataclass
class CacheEntry:
    url: str; response: Dict; timestamp: float; request_count: int = 0

class RateLimiter:
    def __init__(self, min_interval=RATE_LIMIT_WINDOW):
        self.min_interval=min_interval; self.last_call=0.0; self.lock=threading.Lock()
    def wait(self):
        with self.lock:
            elapsed=time.time()-self.last_call
            if elapsed < self.min_interval: time.sleep(self.min_interval-elapsed)
            self.last_call=time.time()

class SearchAPI(ABC):
    @abstractmethod
    def search(self, query, **kwargs): ...
    @property
    @abstractmethod
    def source_name(self): ...
    def _fetch(self, url):
        req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/json"})
        with urllib.request.urlopen(req,timeout=20) as r:
            return json.loads(r.read().decode())

class GitHubSearch(SearchAPI):
    def __init__(self, rate_limiter): self.rate_limiter=rate_limiter
    @property
    def source_name(self): return "github"
    def search(self, query, per_page=5):
        self.rate_limiter.wait()
        url="https://api.github.com/search/repositories?q="+urllib.parse.quote(query)+f"&per_page={per_page}&sort=stars"
        try: data=self._fetch(url)
        except Exception as e: logger.error("GitHub search %s: %s",query,e); return []
        return [{"source":"github","name":i.get("full_name"),"url":i.get("html_url"),
          "description":i.get("description") or "","stars":i.get("stargazers_count",0),
          "license":((i.get("license") or {}).get("spdx_id") or "unknown").lower(),
          "language":i.get("language"),"query":query,
          "api_data":{"forks":i.get("forks_count",0),"open_issues":i.get("open_issues_count",0),
                      "watchers":i.get("watchers_count",0)}} for i in data.get("items",[])]

class HuggingFaceSearch(SearchAPI):
    def __init__(self, rate_limiter): self.rate_limiter=rate_limiter
    @property
    def source_name(self): return "huggingface"
    def search(self, query, limit=5):
        self.rate_limiter.wait()
        url="https://huggingface.co/api/models?search="+urllib.parse.quote(query)+f"&limit={limit}"
        try: data=self._fetch(url)
        except Exception as e: logger.error("HF search %s: %s",query,e); return []
        items=data if isinstance(data,list) else data.get("items",[])
        out=[]
        for i in items:
            lic=str((i.get("cardData") or {}).get("license") or "unknown").lower()
            for t in i.get("tags",[]):
                if t.startswith("license:"): lic=t.split(":",1)[1].lower()
            out.append({"source":"huggingface","name":i.get("id"),
              "url":f"https://huggingface.co/{i.get('id')}","description":i.get("description") or "",
              "likes":i.get("likes",0),"stars":i.get("likes",0),"license":lic,
              "language":i.get("language"),"query":query,
              "api_data":{"pipeline_tag":i.get("pipeline_tag"),"tags":i.get("tags",[])}})
        return out

class GiteeSearch(SearchAPI):
    def __init__(self, rate_limiter): self.rate_limiter=rate_limiter
    @property
    def source_name(self): return "gitee"
    def search(self, query, per_page=5):
        self.rate_limiter.wait()
        url="https://gitee.com/api/v5/search/repositories?q="+urllib.parse.quote(query)+f"&per_page={per_page}"
        try: data=self._fetch(url)
        except Exception as e: logger.error("Gitee search %s: %s",query,e); return []
        items=data if isinstance(data,list) else data.get("items",[])
        return [{"source":"gitee","name":i.get("full_name") or i.get("name"),"url":i.get("html_url"),
          "description":i.get("description") or "","stars":i.get("stargazers_count",0),
          "license":str(i.get("license") or "unknown").lower(),"language":i.get("language"),
          "query":query,"api_data":{"forks":i.get("forks_count",0),
          "open_issues":i.get("open_issues_count",0),"private":i.get("private",False)}} for i in items]

class StackOverflowSearch(SearchAPI):
    def __init__(self, rate_limiter): self.rate_limiter=rate_limiter
    @property
    def source_name(self): return "stackoverflow"
    def search(self, query, limit=5):
        self.rate_limiter.wait()
        url=("https://api.stackexchange.com/2.3/search/advanced?order=desc&sort=relevance&q="
             +urllib.parse.quote(query)+"&site=stackoverflow&filter=!9YdnSMuGh")
        try: data=self._fetch(url)
        except Exception as e: logger.error("SO search %s: %s",query,e); return []
        return [{"source":"stackoverflow","name":i.get("title"),"title":i.get("title"),
          "url":i.get("link"),"score":i.get("score",0),"stars":i.get("score",0),
          "license":"unknown","tags":i.get("tags",[]),"query":query,
          "description":" ".join(i.get("tags",[])),
          "api_data":{"answer_count":i.get("answer_count",0),"is_answered":i.get("is_answered",False)}}
          for i in data.get("items",[])[:limit]]

class PyPISearch(SearchAPI):
    def __init__(self, rate_limiter): self.rate_limiter=rate_limiter
    @property
    def source_name(self): return "pypi"
    def search(self, query, limit=5):
        self.rate_limiter.wait()
        url=f"https://pypi.org/pypi/{urllib.parse.quote(query)}/json"
        try: data=self._fetch(url)
        except Exception as e: logger.error("PyPI search %s: %s",query,e); return []
        info=data.get("info",{})
        return [{"source":"pypi","name":info.get("name"),"url":info.get("package_url"),
          "description":info.get("summary") or "","version":info.get("version"),"stars":0,
          "license":(info.get("license") or "unknown").lower(),"query":query,
          "api_data":{"author":info.get("author"),"requires_python":info.get("requires_python"),
                      "classifiers":info.get("classifiers",[])}}]

@dataclass
class Gap:
    name: str; reason: str; severity: float; mission_weight: float = 0.5
    search_terms: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    @property
    def score(self):
        return round(0.6*self.severity+0.3*self.mission_weight+0.1*(len(self.search_terms)/10.0),4)
    def to_dict(self):
        return {"name":self.name,"reason":self.reason,"severity":self.severity,
          "mission_weight":self.mission_weight,"score":self.score,
          "search_terms":self.search_terms,"tags":self.tags}

class WorldSearch:
    """Unified search: GitHub/HF/Gitee/StackOverflow/PyPI, cache,
    rate-limit. NETWORK OFF by default; offline fixtures only."""
    def __init__(self, allow_network=False, cache_dir=None,
                 min_interval_s=RATE_LIMIT_WINDOW, fixtures=None):
        self.allow_network=allow_network; self.fixtures=fixtures or {}
        self.rate_limiter=RateLimiter(min_interval_s); self.requests_made=0
        self.cache={}; self.cache_dir=Path(cache_dir) if cache_dir else None
        self._db_conn=None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True,exist_ok=True)
            self._db_conn=sqlite3.connect(self.cache_dir/"search_cache.db",check_same_thread=False)
            with self._db_conn:
                self._db_conn.execute("CREATE TABLE IF NOT EXISTS cache (url TEXT PRIMARY KEY,response TEXT NOT NULL,timestamp REAL NOT NULL,request_count INTEGER DEFAULT 0)")
        self.search_apis=[GitHubSearch(self.rate_limiter),HuggingFaceSearch(self.rate_limiter),
          GiteeSearch(self.rate_limiter),StackOverflowSearch(self.rate_limiter),PyPISearch(self.rate_limiter)]
    def queries_for(self, gap, langs=("zh","ja","ko")):
        out=[]
        for term in gap.search_terms or [gap.name]: out.extend(expand_query(term,langs=list(langs)))
        seen=set(); return [q for q in out if not (q in seen or seen.add(q))]
    def search_gap(self, gap, sources=None):
        sources=sources or [a.source_name for a in self.search_apis]
        if not self.allow_network:
            out,seen=[],set()
            for s in sources:
                for c in self.fixtures.get(s,[]):
                    k=c.get("url") or c.get("name")
                    if k and k not in seen: seen.add(k); out.append(dict(c))
            return out
        results,seen,lock=[],set(),threading.Lock()
        def process(source_name):
            api=next((a for a in self.search_apis if a.source_name==source_name),None)
            if not api: return
            for q in self.queries_for(gap):
                for c in api.search(q):
                    k=c.get("url") or c.get("name")
                    with lock:
                        if k and k not in seen: seen.add(k); results.append(c)
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
            list(ex.map(process,sources))
        self.requests_made+=len(sources)
        return results

def detect_gaps(selfhood_status=None,machine_status=None,benchmarks=None,investigator_needs=None):
    gaps=[]; sh=selfhood_status or {}
    for b in sh.get("weak_beliefs",[]):
        gaps.append(Gap(f"evidence:{b}","weak/abstained belief needs better evidence gathering",0.6,0.8,["evidence investigation","agent"],["selfhood","belief"]))
    for g in sh.get("goals",[]):
        if g.get("blocked_by"):
            gaps.append(Gap(f"goal:{g.get('name','?')}",f"goal blocked by {g['blocked_by']}",0.7,0.7,[g["blocked_by"],"self-evolution"],["selfhood","goal"]))
    ms=machine_status or {}
    if ms.get("best_held_out") is not None and ms["best_held_out"]<0.95:
        gaps.append(Gap("evolution-fitness",f"best held-out {ms['best_held_out']} < 0.95",0.8,0.6,["evolutionary algorithm","quality diversity","genetic programming"],["machine","performance"]))
    if ms.get("tools",0)<5:
        gaps.append(Gap("tool-library","few forged tools; capability gaps likely",0.5,0.6,["program synthesis","agent","skill crystallization"],["machine","tools"]))
    for name,result in (benchmarks or {}).items():
        delta=result.get("delta",0) if isinstance(result,dict) else 0
        if delta<0: gaps.append(Gap(f"benchmark:{name}",f"regression delta {delta}",0.75,0.5,[name,"self-improvement"],["benchmark","regression"]))
    for need in investigator_needs or []:
        gaps.append(Gap(f"investigator:{need}","investigator needs this capability",0.65,0.95,[need,"evidence investigation"],["investigator","requirement"]))
    best={}
    for g in gaps:
        if g.name not in best or g.score>best[g.name].score: best[g.name]=g
    return sorted(best.values(),key=lambda g:-g.score)

def license_verdict(license_id):
    lic=(license_id or "unknown").lower()
    if lic in PERMISSIVE:
        return {"license":lic,"verdict":"adoptable-pattern","copy_verbatim":"only with attribution; default reimplement pattern","risk":0.1}
    if lic in COPYLEFT:
        return {"license":lic,"verdict":"idea-only","copy_verbatim":"never; reimplement idea from scratch, no derived code","risk":0.8}
    return {"license":lic,"verdict":"idea-only","copy_verbatim":"never; unknown/restrictive license","risk":0.9}

def _pattern_summary(candidate,gap):
    return (f"Study {candidate.get('name')} ({candidate.get('source')}) for gap '{gap.name}': "
      f"extract the pattern described as '{str(candidate.get('description') or '')[:120]}', "
      "reimplement stdlib-only from scratch, attribute the idea and license; do not copy code verbatim.")

def score_candidate(candidate,gap):
    text=(str(candidate.get("name",""))+" "+str(candidate.get("description",""))+" "
          +" ".join(str(v) for v in candidate.get("api_data",{}).values())).lower()
    terms=[t.lower() for t in gap.search_terms+gap.name.replace(":"," ").replace("-"," ").split()]
    uniq=list(set(terms)); hits=sum(1 for t in uniq if t and t in text)
    relevance=min(1.0,hits/max(1,len(uniq))*2)
    popularity=min(1.0,math.log1p(candidate.get("stars",0) or 0)/math.log1p(1000))
    verdict=license_verdict(candidate.get("license","unknown"))
    license_bonus=0.2 if verdict["verdict"]=="adoptable-pattern" else 0.0
    quality={"github":0.9,"huggingface":0.8,"gitee":0.7,"stackoverflow":0.6,"pypi":0.85}.get(candidate.get("source"),0.5)
    score=round(0.5*relevance+0.25*popularity+0.15*license_bonus+0.1*quality,4)
    return {**candidate,"relevance":round(relevance,4),"popularity":round(popularity,4),
      "license_verdict":verdict,"source_quality":quality,"score":score,
      "pattern_summary":_pattern_summary(candidate,gap)}

def rank_candidates(candidates,gap):
    return sorted([score_candidate(c,gap) for c in candidates if c.get("name")],key=lambda c:-c["score"])

class SelfEnhance:
    """Doug-gated self-improvement loop, hash-chained provenance."""
    def __init__(self, search=None):
        self.search=search or WorldSearch(allow_network=False)
        self.proposals=[]; self.chain=[]; self._prev="genesis"; self.lock=threading.RLock()
        self._log("genesis",{"message":"Initial system state"})
    def _log(self,event,payload):
        with self.lock:
            entry={"event":event,"payload":payload,"prev":self._prev,"timestamp":time.time(),
              "hash":_h(self._prev,event,json.dumps(payload,sort_keys=True,default=str))}
            self._prev=entry["hash"]; self.chain.append(entry); return entry
    def verify_chain(self):
        prev="genesis"
        for e in self.chain:
            if e["prev"]!=prev or e["hash"]!=_h(prev,e["event"],json.dumps(e["payload"],sort_keys=True,default=str)):
                return False
            prev=e["hash"]
        return True
    def propose(self,gap,candidate,trial=None):
        proposal={"id":_h(gap.name,candidate.get("url"),len(self.proposals)),"gap":gap.to_dict(),
          "candidate":{k:candidate.get(k) for k in ("source","name","url","license","score","pattern_summary","relevance","popularity","license_verdict","source_quality")},
          "license_verdict":candidate.get("license_verdict") or license_verdict(candidate.get("license","unknown")),
          "spec":{"module":"self_enhance candidate pattern, stdlib-only reimplementation",
            "description":_pattern_summary(candidate,gap),
            "tests":["offline unit tests for new pattern","full suite green","honest held-out benchmark vs default","performance regression check"],
            "expected_benchmark":"measured before/after with CI; keep default if no win or regression",
            "apply_via":"pull request after Doug approval",
            "implementation_plan":["1. Analyze candidate implementation","2. Extract core pattern","3. Reimplement in stdlib-only Python","4. Write comprehensive tests","5. Benchmark against current implementation","6. Document pattern and license attribution"]},
          "trial":trial or {"ran":False,"note":"sandboxed trial pending"},
          "status":"awaiting_doug_approval","executed":False,"auto_send":False,
          "auto_merge":False,"auto_deploy":False,"created_at":time.time(),"updated_at":time.time()}
        with self.lock:
            self.proposals.append(proposal)
            self._log("proposal",{"id":proposal["id"],"gap":gap.name,"candidate":candidate.get("name"),"score":candidate.get("score")})
        return proposal
    def sandboxed_trial(self,spec_source,tests,timeout=300):
        try:
            from tool_forge import ToolForge, ToolSpec
            result=ToolForge().forge(ToolSpec(name="self_enhance_trial",description="sandboxed self-enhancement trial",source=spec_source,tests=tests,timeout=timeout))
            trial={"ran":True,"ok":bool(result.get("ok")),"fitness":result.get("fitness"),
              "metrics":result.get("metrics",{}),"isolated":True,"duration":result.get("duration",0),
              "note":"trial only; live code unchanged"}
        except Exception as e:
            trial={"ran":False,"error":type(e).__name__}
        self._log("trial",trial); return trial
    def run_cycle(self,selfhood_status=None,machine_status=None,benchmarks=None,
                  investigator_needs=None,top_gaps=3,max_proposals=5):
        gaps=detect_gaps(selfhood_status,machine_status,benchmarks,investigator_needs)
        self._log("gaps_detected",{"count":len(gaps),"top_gaps":[g.name for g in gaps[:top_gaps]]})
        proposals=[]; evaluated=0
        for gap in gaps[:top_gaps]:
            found=self.search.search_gap(gap); evaluated+=len(found)
            candidates=rank_candidates(found,gap)
            self._log("candidates_found",{"gap":gap.name,"count":len(candidates),"top":[c["name"] for c in candidates[:3]]})
            for candidate in candidates[:max_proposals]:
                proposals.append(self.propose(gap,candidate))
        return {"action":"self-enhance","ok":True,"gaps":[g.to_dict() for g in gaps],
          "proposals":[p["id"] for p in proposals],
          "awaiting_doug_approval":len([p for p in self.proposals if p["status"]=="awaiting_doug_approval"]),
          "network":self.search.allow_network,"auto_merge":False,"auto_send":False,"auto_deploy":False,
          "cycle_metrics":{"gaps_analyzed":len(gaps),"candidates_evaluated":evaluated,"proposals_created":len(proposals)}}
    def status(self):
        return {"module":"self_enhance","version":"2.0","proposals":len(self.proposals),
          "awaiting_doug_approval":len([p for p in self.proposals if p["status"]=="awaiting_doug_approval"]),
          "chain_valid":self.verify_chain(),"network":self.search.allow_network,
          "auto_merge":False,"auto_deploy":False,"auto_send":False,
          "approval_required":"Doug, per proposal; approved enhancements apply via PR",
          "consciousness_claim":"unknown; functional architecture only",
          "metrics":{"chain_length":len(self.chain)}}

def status(): return SelfEnhance().status()

def benchmark(seed=7):
    gaps=detect_gaps(selfhood_status={"weak_beliefs":["credential-claim"],"goals":[{"name":"warn-tis","blocked_by":"agent"}]},
      machine_status={"best_held_out":0.90,"tools":2},benchmarks={"wave3":{"delta":-0.005}},
      investigator_needs=["contract search"])
    gap=Gap("evolution-fitness","low",0.8,0.6,["evolutionary algorithm","quality diversity"],["benchmark","performance"])
    cands=[{"source":"github","name":"x/evolutionary-algorithm-qd","url":"https://github.com/x/evo","description":"evolutionary algorithm quality diversity","stars":900,"license":"mit","api_data":{"forks":150}},
      {"source":"gitee","name":"y/unrelated","url":"https://gitee.com/y/z","description":"cooking recipes","stars":5000,"license":"gpl-3.0","api_data":{}},
      {"source":"github","name":"z/evo-unknown-license","url":"https://github.com/z/evo","description":"evolutionary algorithm","stars":10,"license":"unknown","api_data":{}}]
    ranked=rank_candidates(cands,gap)
    return {"gaps_ranked":[g.name for g in gaps],"top_gap":gaps[0].name if gaps else None,
      "top_candidate":ranked[0]["name"],"candidate_scores":{c["name"]:c["score"] for c in ranked},
      "license_verdicts":{c["name"]:c["license_verdict"]["verdict"] for c in ranked},
      "benchmark_metrics":{"gap_diversity":len(set(tuple(g.tags) for g in gaps)),
        "candidate_quality":round(statistics.mean(c["score"] for c in ranked),4),
        "license_compliance":round(statistics.mean(1-c["license_verdict"]["risk"] for c in ranked),4)},
      "network":False,"note":"synthetic fixtures; ranking hygiene only"}

def run_all():
    b=benchmark(); s=SelfEnhance(); cyc=s.run_cycle(
      selfhood_status={"weak_beliefs":["targeted-justice-funding"],"goals":[{"name":"prove-program","blocked_by":"evidence"}]},
      machine_status={"best_held_out":0.973,"tools":3},investigator_needs=["990 donor analysis","FOIA tracking"])
    return {"module":"wave34_self_enhance_v2","benchmark":b,"cycle_gaps":[g["name"] for g in cyc["gaps"]],
      "proposals_created":cyc["cycle_metrics"]["proposals_created"],"status":s.status(),
      "network":False,"auto_merge":False,"auto_send":False}

if __name__=="__main__":
    print(json.dumps(benchmark(),indent=2)); print(json.dumps(status(),indent=2))
