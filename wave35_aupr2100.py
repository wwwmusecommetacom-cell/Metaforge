"""Wave35: AUPR 2100 Universal Problem Solver, integrated into Metaforge.

Doug gave Metaforge his Universal Problem Solver (AUPR 2100) — a
React/TypeScript cross-domain problem-solving system — and directed
its integration on 2026-12-24. This is a faithful Python port of its
concepts (services/auprOrchestrator.ts + auprModules.ts + types.ts):

  DomainDetector            keyword domain scoring (14 domains)
  QuestionDecomposer        split complex questions into sub-questions
  EnhancedKnowledgeExchange publish/subscribe knowledge + entanglements
  ReasoningModule           general solver (+ world-hunger structured plan)
  Math/Ethics/LawModule     specialized solvers
  AdaptivePolymathEngine    learn-from-solution, cross-domain patterns
  ConceptualSynthesisNetwork / CausalDiscoveryEngine /
  PrincipleAbstractionModule / UniversalSimulationEngine (seeded)
  DynamicSolverCompositionEngine  compose blended/principle solvers
  ConsciousnessAndMeaningModule   meaning + ethics evaluation
  SelfArchitectingAndOptimizationModule  component registry; proposals
                            WAIT for Doug (awaiting_doug, never auto)
  EnhancedAUPRSystem        4-stage orchestrated solve pipeline + logs

Honest scope: deterministic offline simulation/reasoning scaffold,
stdlib only, no network. It organizes cross-domain analysis; it does
not prove real-world claims. Graded evidence still applies: beliefs
stay beliefs. Gates: auto_send/auto_merge/auto_deploy=False always.
God first. Mental privacy. Credit: Doug / AUPR 2100.
"""
from __future__ import annotations
import hashlib, math, random, re, time, uuid
from collections import Counter, defaultdict

GOD_FIRST = True
MENTAL_PRIVACY = True
AUTO_SEND = False
AUTO_MERGE = False
AUTO_DEPLOY = False
NETWORK = False
CREDIT = "Doug / Universal Problem Solver (AUPR 2100)"

DOMAIN_KEYWORDS = {
    "math": ["calculate", "solve", "equation", "mass", "area", "volume",
             "theorem", "integral", "derivative", "radius", "algebra",
             "geometry", "statistics", "computation", "model"],
    "law": ["law", "legal", "rights", "statute", "jurisdiction",
            "contract", "crime", "regulation", "justice", "court",
            "liability", "compliance", "legislation", "precedent"],
    "ethics": ["ethics", "moral", "should", "right", "wrong", "dilemma",
               "principles", "values", "responsibility", "fairness",
               "autonomy", "beneficence", "justice", "deontology",
               "consequentialism"],
    "medical": ["health", "disease", "medicine", "symptoms", "diagnosis",
                "treatment", "patient", "virus", "therapy", "pharma",
                "clinical", "healthcare", "epidemiology", "vaccine"],
    "climate": ["climate", "pollution", "global warming", "temperature",
                "environment", "carbon", "emissions", "ecosystem",
                "weather", "sustainability", "renewable", "ecology",
                "biodiversity", "adaptation", "mitigation"],
    "technology": ["ai", "software", "hardware", "algorithm", "data",
                   "network", "cybersecurity", "robotics", "code",
                   "system", "internet", "digital", "nanotechnology",
                   "biotechnology", "automation"],
    "business": ["economy", "market", "finance", "investment", "company",
                 "product", "strategy", "management", "profit", "trade",
                 "commerce", "industry", "startup", "supply chain",
                 "consumer"],
    "social": ["society", "community", "culture", "human", "behavior",
               "policy", "education", "communication", "relationship",
               "demographics", "urbanization", "inequality",
               "social impact"],
    "socioEconomic": ["poverty", "inequality", "development",
                      "social services", "employment", "economic growth",
                      "gdp", "well-being", "human development index",
                      "social mobility", "resource allocation",
                      "wealth distribution"],
    "policyGovernance": ["policy", "government", "legislation",
                         "regulation", "governance", "public sector",
                         "international relations", "treaty",
                         "geopolitics", "public administration",
                         "diplomacy", "political stability",
                         "public trust"],
    "agricultureLogistics": ["agriculture", "farming", "food production",
                             "crop", "livestock", "supply chain",
                             "distribution", "logistics",
                             "food security", "harvest", "irrigation",
                             "aquaculture", "soil health",
                             "food systems", "transportation"],
    "globalChallenge": ["world hunger", "hunger", "global hunger",
                        "food security", "climate change", "pandemic",
                        "global health", "extreme poverty",
                        "sustainability goals", "biodiversity loss",
                        "resource scarcity", "humanitarian aid",
                        "water crisis", "refugee crisis"],
    "educationEmpowerment": ["education", "learning", "skills",
                             "empowerment", "training", "literacy",
                             "awareness", "community development",
                             "capacity building", "knowledge transfer",
                             "public engagement", "skill gap"],
}


def _seed(text):
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)


class DomainDetector:
    def __init__(self, log):
        self.log = log

    def detect(self, question):
        q = question.lower()
        scores = {d: 0 for d in DOMAIN_KEYWORDS}
        scores["general"] = 0
        is_global = any(k in q for k in DOMAIN_KEYWORDS["globalChallenge"])
        if is_global:
            scores["globalChallenge"] += 2
        for domain, keywords in DOMAIN_KEYWORDS.items():
            if domain == "globalChallenge" and is_global:
                continue
            for kw in keywords:
                if kw in q:
                    scores[domain] += 1
        if is_global:
            for d in ("socioEconomic", "policyGovernance",
                      "agricultureLogistics"):
                if scores[d] > 0:
                    scores[d] += 1
            if scores["climate"] > 0 and "climate" in q:
                scores["climate"] += 1
        if all(v == 0 for v in scores.values()):
            scores["general"] = 1
        relevant = dict(sorted(((d, s) for d, s in scores.items() if s > 0),
                               key=lambda kv: -kv[1]))
        self.log("DomainDetector",
                 f'Detected domains for "{question[:50]}...": {relevant}')
        return relevant


class QuestionDecomposer:
    def __init__(self, log):
        self.log = log

    def decompose(self, question):
        parts = re.sub(r"[,;]", ".", question)
        parts = re.sub(r"\s+(and|or|but)\s+", ".", parts, flags=re.I)
        subs = [p.strip() for p in parts.split(".") if p.strip()]
        out = []
        for i, sq in enumerate(subs):
            if sq.endswith("?"):
                out.append(sq)
            elif "?" in question and i == len(subs) - 1:
                out.append(sq + "?")
            elif not sq.endswith((".", "!")):
                out.append(sq + "?")
            else:
                out.append(sq)
        if not out:
            out = [question if question.endswith("?") else question + "?"]
        self.log("QuestionDecomposer",
                 f"Decomposed question into {len(out)} parts.")
        return out


class EnhancedKnowledgeExchange:
    """Publish/subscribe knowledge items with entanglements (links)."""

    def __init__(self, log):
        self.log = log
        self.items = []
        self.entanglements = []

    def publish(self, content, domains, keywords, properties=None):
        item = {"id": uuid.uuid4().hex, "content": content,
                "domains": list(domains), "keywords": list(keywords),
                "properties": properties or {},
                "importance": (properties or {}).get("importance", 0.5),
                "type": (properties or {}).get("type", "fact"),
                "creation_timestamp": time.time(), "access_history": []}
        self.items.append(item)
        return item

    def subscribe(self, domains=None, keywords=None, properties=None):
        min_imp = (properties or {}).get("importance", 0)
        out = []
        for item in self.items:
            if domains and not set(domains) & set(item["domains"]):
                continue
            if keywords and not set(keywords) & set(item["keywords"]):
                continue
            if item["importance"] < min_imp:
                continue
            item["access_history"].append(time.time())
            out.append(item)
        return out

    def create_entanglement(self, a, b, relationship="related", strength=0.5):
        e = {"a": a, "b": b, "relationship": relationship,
             "strength": strength}
        self.entanglements.append(e)
        return e

    def suggest_entanglements(self):
        suggestions = []
        for i, x in enumerate(self.items):
            for y in self.items[i + 1:]:
                shared = set(x["keywords"]) & set(y["keywords"])
                if shared:
                    suggestions.append({
                        "a": x["id"], "b": y["id"],
                        "shared_keywords": sorted(shared),
                        "strength": round(len(shared) /
                                          max(1, len(set(x["keywords"]) |
                                                     set(y["keywords"]))), 3)})
        return sorted(suggestions, key=lambda s: -s["strength"])[:10]


class UniversalSimulationEngine:
    """Seeded deterministic experiment simulation (offline)."""

    def __init__(self, knowledge_exchange, log):
        self.ke = knowledge_exchange
        self.log = log
        self.models = {}
        self.environments = {}

    def register_simulation_model(self, domain, model_id, description):
        self.models[model_id] = {"domain": domain,
                                 "description": description}

    def create_simulation_environment(self, env_id, domains, parameters):
        self.environments[env_id] = {"domains": domains,
                                     "parameters": parameters}

    def run_experiment(self, env_id, hypothesis, iterations=100,
                       stability_threshold=0.95):
        rng = random.Random(_seed(env_id + str(sorted(
            hypothesis.items())) if isinstance(hypothesis, dict)
            else env_id + str(hypothesis)))
        outcomes = [rng.random() for _ in range(max(1, iterations))]
        mean = sum(outcomes) / len(outcomes)
        var = sum((o - mean) ** 2 for o in outcomes) / len(outcomes)
        stability = max(0.0, 1.0 - math.sqrt(var) * 2)
        result = {"environment_id": env_id,
                  "hypothesis_tested": hypothesis,
                  "iterations_completed": len(outcomes),
                  "stability": round(stability, 4),
                  "confidence": round(min(0.95, 0.5 + stability / 2), 4),
                  "outcome_stability": ("stable" if stability >=
                                        stability_threshold else
                                        "variable"),
                  "recommendations": "Simulation only; validate against "
                                     "real evidence before acting."}
        self.log("SimulationEngine",
                 f"Experiment {env_id}: stability={stability:.3f}")
        return result


class AdaptivePolymathEngine:
    """APLE: learns strategy patterns from solved problems."""

    def __init__(self, knowledge_exchange, log, simulation_engine=None):
        self.ke = knowledge_exchange
        self.log = log
        self.simulation_engine = simulation_engine
        self.patterns = defaultdict(int)
        self.cross_domain_patterns = {}
        self.outcomes = []

    def learn_from_solution(self, problem, domain, outcome, steps):
        self.outcomes.append({"problem": problem, "domain": domain,
                              "outcome": outcome})
        for pattern in self._extract_strategy_patterns(steps, domain):
            self.patterns[pattern] += 1
        self._identify_cross_domain_patterns(problem, steps, domain)
        self.log("APLE", f"Learned from {domain} outcome={outcome}")

    def _extract_strategy_patterns(self, steps, domain):
        words = Counter()
        for step in steps:
            for w in re.findall(r"[a-z]{5,}", step.lower()):
                words[w] += 1
        return [f"{domain}:{w}" for w, _ in words.most_common(3)]

    def _identify_cross_domain_patterns(self, problem, steps, primary):
        for domain, keywords in DOMAIN_KEYWORDS.items():
            if domain == primary:
                continue
            if any(k in problem.lower() for k in keywords):
                name = f"{primary}->{domain} transfer"
                self.cross_domain_patterns[name] = \
                    self.cross_domain_patterns.get(name, 0) + 1

    def get_strategic_guidance(self, problem, domain):
        guidance = []
        for name in self.cross_domain_patterns:
            if name.split("->")[0] == domain:
                guidance.append(f"Consider cross-domain pattern: {name}")
        top = [p for p, _ in Counter(self.patterns).most_common(3)
               if p.startswith(domain + ":")]
        guidance += [f"Reuse strategy pattern: {p}" for p in top]
        return guidance or ["No specific guidance yet."]


class ReasoningModule:
    name = "general"

    def __init__(self, knowledge_exchange, log, aple_engine=None):
        self.ke = knowledge_exchange
        self.log = log
        self.aple = aple_engine

    def set_aple_engine(self, aple_engine):
        self.aple = aple_engine

    def report_solution(self, problem, domain, outcome, steps):
        if self.aple:
            self.aple.learn_from_solution(problem, domain, outcome, steps)

    def get_guidance(self, problem, domain):
        if self.aple:
            return self.aple.get_strategic_guidance(problem, domain)
        return ["[APLE: Not available]"]

    def solve(self, question):
        q = question.lower()
        if any(s in q for s in ("world hunger", "global hunger",
                                "solve hunger")):
            plan = {
                "title": "Comprehensive Strategy to Address World Hunger",
                "overview": "Solving world hunger is a complex, "
                            "multifaceted challenge requiring coordinated "
                            "effort: sustainable production, access and "
                            "distribution, poverty reduction, resilience, "
                            "and fair policies.",
                "strategies": [
                    {"strategy": "Enhance Sustainable Agriculture",
                     "details": "Climate-resilient crops, support "
                                "smallholder farmers, reduce post-harvest "
                                "loss.", "potential_impact": "High"},
                    {"strategy": "Improve Access, Distribution, "
                                 "Reduce Waste",
                     "details": "Strengthen supply chains, storage and "
                                "transport, cut food waste.",
                     "potential_impact": "High"},
                    {"strategy": "Address Poverty & Inequality",
                     "details": "Social protection, inclusive growth, "
                                "education and healthcare access.",
                     "potential_impact": "Very High"},
                    {"strategy": "Strengthen Governance & Peace",
                     "details": "Stable governance, address conflict, "
                                "fair trade.", "potential_impact": "High"},
                    {"strategy": "Technology & Innovation",
                     "details": "Data, AI and biotechnology for "
                                "precision agriculture and famine early "
                                "warning.", "potential_impact": "Medium"},
                    {"strategy": "Empower Communities & Education",
                     "details": "Nutrition education, community-led "
                                "initiatives, local decision-making.",
                     "potential_impact": "High"}],
                "cross_cutting_themes": ["International Cooperation",
                                         "Climate Adaptation",
                                         "Gender Equality",
                                         "Data & Monitoring"],
                "conclusion": "A sustained, holistic approach backed by "
                              "political will and funding is essential."}
            return {"solution": plan, "confidence": 0.85}
        knowledge = self.ke.subscribe(keywords=re.findall(
            r"[a-z]{5,}", q)[:5])
        hint = ""
        if knowledge:
            hint = (f" Drawing on {len(knowledge)} knowledge item(s) "
                    "in the exchange.")
        return {"solution": f"Structured analysis of: '{question}'."
                            f"{hint} Decompose, gather graded evidence "
                            "(proven/reported/alleged/belief), test "
                            "options, then act with Doug's approval.",
                "confidence": 0.5}


class MathModule(ReasoningModule):
    name = "math"

    def solve(self, question):
        q = question.lower()
        m = re.search(r"area of a circle with radius\s+(\d+\.?\d*)", q)
        if m:
            r = float(m.group(1))
            result = (f"The area of a circle with radius {r} is "
                      f"approximately {math.pi * r ** 2:.2f}.")
            self.ke.publish(result, ["math"],
                            ["area", "circle", "radius", "calculation"],
                            {"importance": 0.7})
            self.report_solution(question, "math", "success", [result])
            return {"solution": result, "confidence": 0.95}
        expr = re.search(r"(\d+\.?\d*)\s*([+\-*/x])\s*(\d+\.?\d*)", q)
        if expr:
            a, op, b = float(expr.group(1)), expr.group(2), \
                float(expr.group(3))
            if op == "/" and b == 0:
                return {"solution": "Division by zero is undefined.",
                        "confidence": 0.95}
            val = {"+" : a + b, "-": a - b, "*": a * b, "x": a * b,
                   "/": a / b}[op]
            return {"solution": f"{a} {op} {b} = {val:g}",
                    "confidence": 0.95}
        return {"solution": f"Math analysis of: '{question}'. Identify "
                            "variables, choose a model, compute, and "
                            "check units and edge cases.",
                "confidence": 0.6}


class EthicsModule(ReasoningModule):
    name = "ethics"

    def solve(self, question):
        return {"solution": f"Ethics analysis of: '{question}'. Weigh "
                            "autonomy, beneficence, non-maleficence, "
                            "justice and fairness; name stakeholders and "
                            "tensions; prefer the option that protects "
                            "the vulnerable and preserves mental privacy.",
                "confidence": 0.65}


class LawModule(ReasoningModule):
    name = "law"

    def solve(self, question):
        return {"solution": f"Law analysis of: '{question}'. Identify "
                            "jurisdiction, rights, statutes and "
                            "precedent; separate proven facts from "
                            "allegations; lawful public-records routes "
                            "only. Not legal advice.",
                "confidence": 0.6}


class ConceptualSynthesisNetwork:
    def __init__(self, knowledge_exchange, log):
        self.ke = knowledge_exchange
        self.log = log

    def synthesize_concepts(self, domains=None, keywords=None):
        items = self.ke.subscribe(domains, keywords)
        concepts = []
        seen = Counter()
        for item in items:
            seen.update(item["keywords"])
        for kw, count in seen.most_common(5):
            concepts.append({"concept": kw, "support": count,
                             "domains": domains or []})
        self.log("CSN", f"Synthesized {len(concepts)} concept(s).")
        return concepts


class CausalDiscoveryEngine:
    def __init__(self, knowledge_exchange, log):
        self.ke = knowledge_exchange
        self.log = log

    def discover_causality(self, domains=None, keywords=None):
        items = self.ke.subscribe(domains, keywords)
        links = []
        for item in items:
            doms = item["domains"]
            for i in range(len(doms) - 1):
                links.append(f"{doms[i]} may influence {doms[i + 1]} "
                             f"(hypothesis, needs evidence)")
        links = sorted(set(links))[:5]
        self.log("CDE", f"Causal hypotheses: {len(links)}")
        return links


class PrincipleAbstractionModule:
    def __init__(self, knowledge_exchange, log, simulation_engine=None):
        self.ke = knowledge_exchange
        self.log = log
        self.simulation_engine = simulation_engine
        self.principles = []

    def abstract_principles(self, domains=None, keywords=None):
        items = self.ke.subscribe(domains, keywords)
        kw_counts = Counter()
        for item in items:
            kw_counts.update(item["keywords"])
        out = []
        for kw, count in kw_counts.most_common(3):
            if count < 2:
                continue
            principle = {"id": uuid.uuid4().hex,
                         "text": f"Recurring factor '{kw}' links "
                                 f"{count} knowledge items; treat as a "
                                 "candidate principle until tested.",
                         "type": "principle", "primary_concept": kw,
                         "related_concepts": [k for k, _ in
                                              kw_counts.most_common(5)
                                              if k != kw],
                         "domains": domains, "confidence":
                         round(min(0.9, 0.4 + count * 0.1), 3),
                         "supporting_insights_count": count}
            self.principles.append(principle)
            out.append(principle)
        self.log("PAM", f"Abstracted {len(out)} principle(s).")
        return out

    def get_principles(self, domains=None, keywords=None):
        return list(self.principles)


class DynamicSolverCompositionEngine:
    """Compose a solver: blend domains, or principle-guided general."""

    def __init__(self, solvers, knowledge_exchange, aple, pam, log):
        self.solvers = solvers
        self.ke = knowledge_exchange
        self.aple = aple
        self.pam = pam
        self.log = log

    def compose_solver_approach(self, question, relevant_domains):
        if "globalChallenge" in relevant_domains or any(
                s in question.lower() for s in
                ("world hunger", "global hunger", "solve hunger")):
            return self.solvers["general"]
        domains = [d for d in relevant_domains
                   if d in self.solvers and d != "general"]
        if len(domains) >= 2:
            ke, aple, log = self.ke, self.aple, self.log
            solvers = self.solvers

            class BlendedSolver(ReasoningModule):
                name = "+".join(domains)

                def solve(self, q):
                    parts, confs = [], []
                    for d in domains:
                        r = solvers[d].solve(q)
                        sol = r["solution"]
                        parts.append(f"[{d}] " + (sol if isinstance(
                            sol, str) else sol.get("overview", "")))
                        confs.append(r.get("confidence", 0.6))
                    return {"solution": "\n".join(parts),
                            "confidence": round(sum(confs) /
                                                len(confs), 3)}
            self.log("DSCE", f"Blended solver for {domains}")
            return BlendedSolver(ke, log, aple)
        if domains:
            return self.solvers[domains[0]]
        return self.solvers["general"]


class ConsciousnessAndMeaningModule:
    def __init__(self, knowledge_exchange, log):
        self.ke = knowledge_exchange
        self.log = log

    def analyze_meaning(self, question, solution_summary):
        return {"question": question,
                "solution_summary": solution_summary,
                "value_alignments": {
                    "human_dignity": {"score": 0.8, "rationale":
                                      "Protects people first."},
                    "truth": {"score": 0.8, "rationale":
                              "Graded evidence, beliefs marked."}},
                "meaning_perspectives": [
                    "Progress that preserves dignity and mental privacy "
                    "is meaningful progress."],
                "potential_implications": [
                    "Solutions should strengthen, not replace, human "
                    "agency."],
                "confidence": 0.65}

    def evaluate_ethical_dimensions(self, question, solution):
        return {"question": question, "solution_summary": solution,
                "ethical_principles": {
                    "non_maleficence": {"score": 0.8, "notes":
                                        "Avoid harm first."},
                    "justice": {"score": 0.75, "notes":
                                "Fair distribution of benefit/burden."}},
                "stakeholders": [{"type": "affected people",
                                  "impact": 0.8,
                                  "description": "Primary bearers of "
                                                 "benefit and risk."}],
                "ethical_tensions": ["Speed vs. consent and safety."],
                "recommendations": [
                    "Get informed consent; keep Doug's approval gate; "
                    "prefer reversible steps."],
                "confidence": 0.65}


class SelfArchitectingAndOptimizationModule:
    """Registry + improvement proposals. Proposals await Doug."""

    def __init__(self, log):
        self.log = log
        self.components = {}
        self.connections = []

    def register_component(self, name, kind, meta=None):
        self.components[name] = {"kind": kind, "meta": meta or {}}

    def connect_components(self, a, b, relationship):
        self.connections.append({"a": a, "b": b,
                                 "relationship": relationship})

    def analyze_architecture(self):
        opportunities = []
        connected = set()
        for c in self.connections:
            connected.add(c["a"])
            connected.add(c["b"])
        for name in self.components:
            if name not in connected:
                opportunities.append({
                    "change_type": "connect", "component_id": name,
                    "description": f"Component {name} is isolated; "
                                   "consider connecting it.",
                    "status": "awaiting_doug", "auto_merge": False,
                    "auto_send": False, "auto_deploy": False,
                    "priority": 0.5, "complexity": 0.3})
        return {"components": len(self.components),
                "connections": len(self.connections),
                "optimization_opportunities": opportunities}


class EnhancedAUPRSystem:
    """The AUPR 2100 orchestrator: 4-stage solve pipeline."""

    def __init__(self, log_updater=None):
        self.logs = []

        def log(source, message, type="info", data=None):
            entry = {"id": uuid.uuid4().hex, "timestamp": time.time(),
                     "source": source, "message": message,
                     "type": type, "data": data}
            self.logs.append(entry)
            if log_updater:
                log_updater(entry)
        self.log = log
        self.log("AUPRSystem", "Enhanced AUPR System (Year 2100 Vision) "
                               "initializing...", "system")
        self.knowledge_exchange = EnhancedKnowledgeExchange(log)
        self.simulation_engine = UniversalSimulationEngine(
            self.knowledge_exchange, log)
        self.aple_engine = AdaptivePolymathEngine(
            self.knowledge_exchange, log, self.simulation_engine)
        self.pam_module = PrincipleAbstractionModule(
            self.knowledge_exchange, log, self.simulation_engine)
        self.detector = DomainDetector(log)
        self.decomposer = QuestionDecomposer(log)
        self.solvers = {
            "math": MathModule(self.knowledge_exchange, log,
                               self.aple_engine),
            "ethics": EthicsModule(self.knowledge_exchange, log,
                                   self.aple_engine),
            "law": LawModule(self.knowledge_exchange, log,
                             self.aple_engine),
            "general": ReasoningModule(self.knowledge_exchange, log,
                                       self.aple_engine)}
        self.dsce_engine = DynamicSolverCompositionEngine(
            self.solvers, self.knowledge_exchange, self.aple_engine,
            self.pam_module, log)
        self.csn_network = ConceptualSynthesisNetwork(
            self.knowledge_exchange, log)
        self.cde_engine = CausalDiscoveryEngine(
            self.knowledge_exchange, log)
        self.cmm_module = ConsciousnessAndMeaningModule(
            self.knowledge_exchange, log)
        self.saom_module = SelfArchitectingAndOptimizationModule(log)
        self._register_components()
        self._seed_foundational_knowledge()
        self.log("AUPRSystem", "System initialization complete.",
                 "system")

    def _register_components(self):
        for name, kind, purpose in (
                ("knowledge_exchange", "knowledge",
                 "Central knowledge hub"),
                ("simulation_engine", "simulation",
                 "Experimentation environment"),
                ("aple_engine", "learning",
                 "Meta-learning and cross-domain adaptation"),
                ("pam_module", "abstraction",
                 "Abstracts universal principles"),
                ("dsce_engine", "composition",
                 "Dynamically composes solver approaches"),
                ("csn_network", "synthesis",
                 "Conceptual Synthesis Network"),
                ("cde_engine", "discovery", "Causal Discovery Engine"),
                ("cmm_module", "meaning",
                 "Reasons about meaning and ethics")):
            self.saom_module.register_component(name, kind,
                                                {"purpose": purpose})
        for name in self.solvers:
            self.saom_module.register_component(
                f"{name}_solver", "solver",
                {"purpose": f"Solver for {name} domain"})
            self.saom_module.connect_components(
                f"{name}_solver", "knowledge_exchange", "bidirectional")
            self.saom_module.connect_components(
                f"{name}_solver", "aple_engine", "learning_feedback")
        self.saom_module.connect_components("aple_engine", "dsce_engine",
                                            "guidance")
        self.saom_module.connect_components("pam_module", "dsce_engine",
                                            "principles")

    def _seed_foundational_knowledge(self):
        ke = self.knowledge_exchange
        ke.publish({"topic": "World Hunger",
                    "description": "Lack of access to sufficient, safe, "
                                   "nutritious food; production, "
                                   "distribution, poverty, governance."},
                   ["globalChallenge", "socioEconomic",
                    "agricultureLogistics", "policyGovernance"],
                   ["world hunger", "food security", "global issues",
                    "famine", "malnutrition"],
                   {"importance": 0.95, "type": "problem_definition"})
        ke.publish({"concept": "Sustainable Development Goals (SDGs)",
                    "description": "17 interlinked global goals; SDG 2 "
                                   "Zero Hunger."},
                   ["globalChallenge", "policyGovernance",
                    "socioEconomic"],
                   ["sdgs", "sustainability", "zero hunger",
                    "global goals", "agenda 2030"],
                   {"importance": 0.9, "type": "framework"})
        ke.publish({"principle": "Food as a Human Right",
                    "description": "Right to adequate food recognized "
                                   "in international law."},
                   ["ethics", "law", "globalChallenge"],
                   ["human rights", "food security", "ethics",
                    "international law"],
                   {"importance": 0.92, "type": "principle"})
        ke.publish({"strategy_concept": "Integrated Approach",
                    "description": "Complex challenges need integrated "
                                   "strategies addressing multiple root "
                                   "causes at once."},
                   ["globalChallenge", "policyGovernance"],
                   ["holistic approach", "systems thinking",
                    "integrated solutions"],
                   {"importance": 0.8, "type": "principle"})

    def solve_problem(self, complex_question):
        start = time.time()
        self.log("AUPRSystem",
                 f'Processing complex question: '
                 f'"{complex_question[:70]}..."', "system")
        self.log("AUPRSystem", "Stage 1: Question Analysis & "
                               "Decomposition")
        sub_questions = self.decomposer.decompose(complex_question)
        component_solutions = {}
        metrics = {}
        self.log("AUPRSystem",
                 f"Stage 2: Processing {len(sub_questions)} "
                 "sub-questions")
        for i, sq in enumerate(sub_questions):
            sq_start = time.time()
            domains = self.detector.detect(sq)
            words = sq.lower().split()
            self.csn_network.synthesize_concepts(list(domains), words)
            self.cde_engine.discover_causality(list(domains), words)
            self.pam_module.abstract_principles(list(domains), words)
            solver = self.dsce_engine.compose_solver_approach(sq, domains)
            output = solver.solve(sq)
            if isinstance(output, str):
                output = {"solution": output, "confidence": 0.6}
            output.setdefault("confidence", 0.7)
            sol_text = output["solution"] if isinstance(
                output["solution"], str) else output["solution"].get(
                "title", "Analysis of structured plan")
            if domains.get("ethics", 0) > 0 or "ethical" in sq.lower() \
                    or "meaning" in sq.lower():
                output["meaning_analysis"] = \
                    self.cmm_module.analyze_meaning(sq, sol_text)
                output["ethics_evaluation"] = \
                    self.cmm_module.evaluate_ethical_dimensions(
                        sq, sol_text)
            component_solutions[sq] = output
            outcome = ("failure" if "unable to solve" in
                       sol_text.lower() else "success")
            solver.report_solution(sq, next(iter(domains), "general"),
                                   outcome, [sol_text])
            metrics[sq] = {"processing_time": time.time() - sq_start,
                           "complexity": len(sq) / 20,
                           "domains_involved": len(domains),
                           "domains": domains,
                           "solver": getattr(solver, "name", "general")}
        self.log("AUPRSystem", "Stage 3: Synthesizing complete solution")
        integrated = self._synthesize(complex_question,
                                      component_solutions)
        insights = self._insights(component_solutions)
        confidence = self._confidence(component_solutions)
        self.log("AUPRSystem", "Stage 4: Self-evaluation and "
                               "architectural review")
        arch = self.saom_module.analyze_architecture()
        final = {"original_question": complex_question,
                 "sub_questions_count": len(sub_questions),
                 "component_solutions": component_solutions,
                 "integrated_solution": integrated,
                 "insights": insights,
                 "confidence": confidence,
                 "performance_metrics": {
                     "total_processing_time": time.time() - start,
                     "sub_question_metrics": metrics},
                 "architecture": arch,
                 "credit": CREDIT,
                 "auto_send": False, "auto_merge": False,
                 "auto_deploy": False, "network": False,
                 "evidence_grade": "simulation/analysis; not proof"}
        self.knowledge_exchange.publish(
            {"question": complex_question, "insights": insights},
            ["general", "synthesized_solution"],
            complex_question.lower().split()[:5],
            {"importance": confidence, "type": "theory"})
        self.log("AUPRSystem",
                 f"Problem solving complete. Overall confidence: "
                 f"{confidence:.2f}", "success")
        return final

    def _synthesize(self, question, component_solutions):
        lines = [f'Regarding the complex question: "{question}"', "",
                 "AUPR 2100 analysis (simulation/analysis, graded "
                 "evidence still applies):", ""]
        first_key = next(iter(component_solutions), None)
        first = component_solutions.get(first_key) if first_key else None
        if first and isinstance(first["solution"], dict):
            plan = first["solution"]
            lines += [f"**{plan['title']}**", "", plan["overview"], "",
                      "Key Strategies Identified:"]
            for strat in plan["strategies"]:
                lines.append(f"  * **{strat['strategy']}**: "
                             f"{strat['details']}")
                if strat.get("potential_impact"):
                    lines.append("    (Simulated Potential Impact: "
                                 f"{strat['potential_impact']})")
            if plan.get("cross_cutting_themes"):
                lines += ["", "Critical Cross-Cutting Themes: " +
                          ", ".join(plan["cross_cutting_themes"]) + "."]
            lines += ["", "Concluding Perspective: " +
                      plan.get("conclusion", "A sustained and holistic "
                                             "approach is essential.")]
        else:
            lines.append(f"The problem was analyzed across "
                         f"{len(component_solutions)} facet(s):")
            for idx, (sq, resp) in enumerate(
                    component_solutions.items(), 1):
                sol = resp["solution"]
                text = sol if isinstance(sol, str) else sol.get(
                    "overview", "Structured analysis performed.")
                lines += ["", f"--- Analysis Facet {idx}: {sq} ---",
                          f"  Key Finding: {text[:400]}"]
                if resp.get("ethics_evaluation"):
                    lines.append("  Ethical Highlight: " +
                                 resp["ethics_evaluation"]
                                 ["recommendations"][0])
            lines += ["", "--- Overall Consolidated Synthesis ---",
                      "Multi-domain strategy: address each facet, "
                      "verify with graded evidence, prefer reversible "
                      "lawful steps, and keep Doug's approval gate."]
        return "\n".join(lines)

    def _insights(self, component_solutions):
        insights = []
        for resp in component_solutions.values():
            sol = resp["solution"]
            if isinstance(sol, dict) and sol.get("strategies"):
                s = sol["strategies"][0]
                insights.append(f"Key Strategy: {s['strategy']}")
            elif isinstance(sol, str) and len(sol) > 20 and \
                    len(insights) < 3:
                insights.append(f"Core Finding: {sol[:90]}...")
            if resp.get("ethics_evaluation") and not any(
                    i.startswith("Ethical") for i in insights):
                insights.append("Ethical consideration: " +
                                resp["ethics_evaluation"]
                                ["recommendations"][0])
        if len(component_solutions) > 1:
            insights.append("Cross-cutting Insight: interconnected "
                            "facets need holistic, multi-domain "
                            "reasoning.")
        return insights[:5]

    def _confidence(self, component_solutions):
        if not component_solutions:
            return 0.0
        vals = [r.get("confidence", 0.7)
                for r in component_solutions.values()]
        return round(sum(vals) / len(vals), 4)


_SYSTEM = None


def solve(problem):
    """Chat/trigger entry: solve one problem, return reply + result."""
    global _SYSTEM
    if _SYSTEM is None:
        _SYSTEM = EnhancedAUPRSystem()
    result = _SYSTEM.solve_problem(problem)
    reply = (result["integrated_solution"] + "\n\nInsights:\n" +
             "\n".join("- " + i for i in result["insights"]) +
             f"\nConfidence (simulation): {result['confidence']:.2f}. "
             "Nothing sent/merged/deployed without your approval, "
             "Doug. God first.")
    return {"module": "aupr2100", "reply": reply, "result": result,
            "auto_send": False, "auto_merge": False,
            "auto_deploy": False, "network": False}


BENCH_PROBLEMS = [
    ("How do we reduce world hunger and improve food security "
     "policy?", {"globalChallenge", "agricultureLogistics",
                   "policyGovernance"}),
    ("Calculate the area of a circle with radius 5 and explain the "
     "ethics of using the model", {"math", "ethics"}),
    ("What law protects human rights and fairness in court?",
     {"law", "ethics"}),
    ("How can climate emissions policy improve public health?",
     {"climate", "policyGovernance", "medical"}),
    ("Design education training to reduce poverty and inequality",
     {"educationEmpowerment", "socioEconomic"}),
    ("Build AI software for cybersecurity data networks",
     {"technology"}),
]


def benchmark():
    """AUPR vs single general-solver baseline, matched problems.

    Metric: expected-domain recall. Baseline = general solver only,
    no detection/decomposition (recall 0 by construction on domains,
    one facet). Honest: this measures routing/organization on
    synthetic keyword problems, not real-world solving power.
    """
    system = EnhancedAUPRSystem()
    aupr_recalls, facets = [], []
    for problem, expected in BENCH_PROBLEMS:
        result = system.solve_problem(problem)
        detected = set()
        for m in result["performance_metrics"][
                "sub_question_metrics"].values():
            detected.update(m["domains"])
        aupr_recalls.append(len(expected & detected) / len(expected))
        facets.append(result["sub_questions_count"])
    aupr = sum(aupr_recalls) / len(aupr_recalls)
    return {"problems": len(BENCH_PROBLEMS),
            "aupr_domain_recall": round(aupr, 4),
            "baseline_general_only_recall": 0.0,
            "recall_gain": round(aupr, 4),
            "avg_sub_questions": round(sum(facets) / len(facets), 2),
            "baseline_facets": 1,
            "note": "synthetic keyword routing/organization only; "
                    "not real-world proof; baseline has no domain "
                    "detection by construction"}


if __name__ == "__main__":
    import json, sys
    problem = " ".join(sys.argv[1:]) or \
        "How do we end world hunger fairly?"
    print(solve(problem)["reply"])
    print(json.dumps(benchmark(), indent=2))
