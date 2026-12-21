#!/usr/bin/env python3
"""Wave-5 patterns from native-terminology search (2026-12-21).

Doug's insight: searching only "generative AI / machine learning"
misses native code. Native terms (自我进化, 自己進化, 자기진화,
符號迴歸...) surfaced finds English waves missed. Patterns
reimplemented stdlib-only, no code copied; licenses/sources in
RESEARCH_SOURCES.md wave 5 + TERMINOLOGY.md.

1. expand_query -- multilingual search expansion (zh-Hans/zh-Hant/
   ja/ko/de/fr/ru/hi/es) so investigator/knowledge search speaks
   native vocab.
2. GeneCapsuleRegistry -- EvoMap Evolver (China) Genome Evolution
   Protocol pattern: atomic genes + composite capsules + append-
   only hash-chained events; signal->select->mutate->log.
3. SelfEvolverLoop -- ModelScope AgentEvolver (Alibaba, Apache-2.0)
   Self-Questioning / Self-Navigating / Self-Attributing.
4. DualLoopGate -- Shanghai AI Lab Sage Evolve pattern: optimizer
   loop black-box separated from evaluator loop; experiment-tree
   memory; data admission gate with rollback on regression.
5. SkillCrystallizer -- GenericAgent (China) pattern: exploration
   path -> crystallized reusable skill, seed-small grow-skill-tree.
6. SubexpressionPool -- RGP (IJCAI 2026) progressive subexpression
   reuse for symbolic regression: retain/reintroduce useful parts.
God first, mental privacy, honest claims; no consciousness claims.
"""
from __future__ import annotations
import hashlib, json, math, random
from collections import Counter, defaultdict

GLOSSARY = {
 "generative AI": {"zh":"生成式人工智能","zh-TW":"生成式人工智慧","ja":"生成AI","ko":"생성형 인공지능","de":"generative KI","fr":"IA générative","ru":"генеративный ИИ","hi":"जनरेटिव एआई","es":"IA generativa"},
 "large language model": {"zh":"大语言模型","zh-TW":"大型語言模型","ja":"大規模言語モデル","ko":"대규모 언어모델","de":"große Sprachmodelle","fr":"grands modèles de langage","ru":"большие языковые модели","hi":"बड़े भाषा मॉडल"},
 "agent": {"zh":"智能体","zh-TW":"智能體","ja":"エージェント","ko":"에이전트"},
 "self-evolution": {"zh":"自我进化","zh-TW":"自我演化","ja":"自己進化","ko":"자기진화","de":"selbstverbessernde Agenten","fr":"agents auto-améliorants","ru":"самообучающиеся агенты","hi":"स्व-विकसित एजेंट","es":"agentes autoevolutivos"},
 "evolutionary algorithm": {"zh":"进化算法","ja":"進化計算","ko":"진화연산","de":"evolutionäre Programmierung"},
 "genetic programming": {"zh":"遗传编程","zh-TW":"遺傳編程","ja":"遺伝的プログラミング","ko":"유전 프로그래밍","fr":"programmation génétique","ru":"генетическое программирование","hi":"आनुवंशिक प्रोग्रामिंग","es":"programación genética"},
 "swarm intelligence": {"zh":"群体智能","zh-TW":"群體智能","ja":"群知能","ko":"군집지능","de":"Schwarmintelligenz","fr":"intelligence en essaim","ru":"роевой интеллект"},
 "program synthesis": {"zh":"程序合成","ja":"プログラム合成","ko":"프로그램 합성"},
 "symbolic regression": {"zh":"符号回归","zh-TW":"符號迴歸","ja":"記号回帰","ko":"기호 회귀","de":"symbolische Regression","fr":"régression symbolique","ru":"символьная регрессия","es":"regresión simbólica"},
 "reinforcement learning": {"zh":"强化学习","zh-TW":"強化學習","ja":"強化学習","ko":"강화학습"},
 "quality diversity": {"zh":"质量多样性"},
 "consciousness": {"zh":"意识","ja":"意識"},
 "self-model": {"ja":"自己モデル"},
 "open source": {"zh":"开源","zh-TW":"開放原始碼","ja":"オープンソース","ko":"오픈소스"},
}
def expand_query(term, langs=None):
    row = GLOSSARY.get(term.lower(), {})
    out = [term] + [v for k, v in row.items() if langs is None or k in langs]
    return list(dict.fromkeys(out))
def expand_terms(terms, langs=None):
    return {t: expand_query(t, langs) for t in terms}

def _h(x): return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()

class GeneCapsuleRegistry:
    """GEP pattern: genes (atomic), capsules (composites), events."""
    def __init__(self): self.genes={}; self.capsules={}; self.events=[]; self._prev="genesis"
    def _log(self, kind, payload):
        e={"kind":kind,"payload":payload,"prev":self._prev}; e["hash"]=_h(e)
        self._prev=e["hash"]; self.events.append(e); return e
    def add_gene(self, name, pattern, fitness=0.0):
        g={"name":name,"pattern":pattern,"fitness":fitness,"id":_h([name,pattern])[:12]}
        self.genes[name]=g; self._log("gene",g); return g
    def add_capsule(self, name, gene_names):
        missing=[g for g in gene_names if g not in self.genes]
        if missing: raise KeyError(missing)
        c={"name":name,"genes":list(gene_names),
           "fitness":sum(self.genes[g]["fitness"] for g in gene_names)/max(1,len(gene_names))}
        self.capsules[name]=c; self._log("capsule",c); return c
    def select(self, signal):
        pool=list(self.genes.values())+list(self.capsules.values())
        scored=sorted(pool, key=lambda x:-(x["fitness"]+ (0.1 if signal.lower() in str(x).lower() else 0)))
        chosen=scored[0] if scored else None
        self._log("select",{"signal":signal,"chosen":chosen["name"] if chosen else None})
        return chosen
    def verify(self):
        prev="genesis"
        for e in self.events:
            if e["prev"]!=prev: return False
            body={k:e[k] for k in ("kind","payload","prev")}
            if _h(body)!=e["hash"]: return False
            prev=e["hash"]
        return True

class SelfEvolverLoop:
    """AgentEvolver: questioning / navigating / attributing."""
    def __init__(self): self.tasks=[]; self.experience=[]; self.credit=Counter()
    def self_question(self, domains, n=5, seed=0):
        rng=random.Random(seed)
        self.tasks=[f"{rng.choice(domains)}:task-{i}" for i in range(n)]
        return self.tasks
    def self_navigate(self, task):
        hits=[e for e in self.experience if e["domain"]==task.split(":")[0]]
        return {"task":task,"reused":len(hits),
                "guidance":hits[-1]["lesson"] if hits else None}
    def self_attribute(self, trajectory, reward):
        # credit split by step novelty (first occurrence gets more)
        seen=set(); weights=[]
        for s in trajectory:
            weights.append(1.0 if s not in seen else 0.3); seen.add(s)
        tot=sum(weights) or 1
        for s,w in zip(trajectory,weights): self.credit[s]+=reward*w/tot
        return dict(self.credit)
    def record(self, domain, lesson, success=True):
        self.experience.append({"domain":domain,"lesson":lesson,"success":success})

class DualLoopGate:
    """Sage Evolve: black-box evaluator, admission gate, rollback."""
    def __init__(self, evaluator):
        self._evaluator=evaluator  # optimizer never sees test items
        self.best=None; self.best_score=-math.inf; self.tree=[]
    def propose(self, candidate, hypothesis=""):
        score=self._evaluator(candidate)  # only score/diagnosis returned
        node={"candidate":str(candidate)[:80],"hypothesis":hypothesis,"score":score,
              "admitted":score>self.best_score}
        self.tree.append(node)
        if node["admitted"]:
            node["rollback_point"]=self.best
            self.best, self.best_score = candidate, score
        return {"score":score,"admitted":node["admitted"],
                "diagnosis":"improved" if node["admitted"] else "regression-or-flat: rolled back"}
    def status(self): return {"best_score":self.best_score,"experiments":len(self.tree)}

class SkillCrystallizer:
    """GenericAgent: exploration path -> reusable skill."""
    def __init__(self): self.skills={}
    def crystallize(self, name, path, success=True):
        if not success: return None
        s={"name":name,"path":list(path),"uses":0,"successes":0}
        self.skills[name]=s; return s
    def reuse(self, name, success=True):
        s=self.skills[name]; s["uses"]+=1; s["successes"]+=int(success)
        return s["path"]
    def reliability(self, name):
        s=self.skills[name]; return s["successes"]/s["uses"] if s["uses"] else None

class SubexpressionPool:
    """RGP progressive subexpression reuse."""
    def __init__(self, capacity=50):
        self.capacity=capacity; self.counts=Counter(); self.fitness={}
    def observe(self, subexpr, fitness):
        self.counts[subexpr]+=1
        self.fitness[subexpr]=max(fitness, self.fitness.get(subexpr,-math.inf))
        if len(self.counts)>self.capacity:
            worst=min(self.counts, key=lambda k:(self.fitness[k],self.counts[k]))
            del self.counts[worst]; self.fitness.pop(worst,None)
    def seed_population(self, n, seed=0):
        rng=random.Random(seed)
        items=sorted(self.counts, key=lambda k:-self.fitness[k])
        if not items: return []
        weights=[max(0.01,self.fitness[k]) for k in items]
        return rng.choices(items, weights=weights, k=n)

def benchmark():
    # query expansion coverage
    terms=list(GLOSSARY); expanded=sum(len(expand_query(t))-1 for t in terms)
    # dual-loop vs accept-all on noisy candidates
    rng=random.Random(7); truth={i:rng.random() for i in range(50)}
    gate=DualLoopGate(lambda c: truth[c]); accept_last=None
    for i in range(50): gate.propose(i); accept_last=i
    # subexpression pool seeding quality
    pool=SubexpressionPool()
    for i in range(20): pool.observe(f"s{i}", i/20)
    seeds=pool.seed_population(100, seed=1)
    seed_q=sum(pool.fitness[s] for s in seeds)/len(seeds)
    return {"terms":len(terms),"native_expansions":expanded,
      "dual_loop_best":round(gate.best_score,4),
      "accept_last_score":round(truth[accept_last],4),
      "pool_seed_mean_fitness":round(seed_q,4),
      "pool_uniform_mean":round(sum(i/20 for i in range(20))/20,4),
      "note":"synthetic mechanism demo, labelled"}
def status():
    return {"module":"wave5_patterns","terms":len(GLOSSARY),
            "auto_send":False,"consciousness_claim":"unknown"}
if __name__=="__main__":
    print(json.dumps(benchmark(),indent=2,ensure_ascii=False))
