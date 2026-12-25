"""Wave35 AUPR 2100 integration tests."""
import wave35_aupr2100 as w
import wave29_chat as chat
import wave31_triggers as triggers


def test_gates_closed():
    assert w.AUTO_SEND is False and w.AUTO_MERGE is False
    assert w.AUTO_DEPLOY is False and w.NETWORK is False
    assert w.GOD_FIRST and w.MENTAL_PRIVACY


def test_domain_detector():
    d = w.EnhancedAUPRSystem().detector.detect(
        "world hunger food security policy")
    assert d["globalChallenge"] >= 2
    assert "policyGovernance" in d


def test_decomposer():
    subs = w.EnhancedAUPRSystem().decomposer.decompose(
        "calculate area and explain ethics?")
    assert len(subs) == 2


def test_math_solver_circle():
    r = w.solve("area of a circle with radius 5")
    assert "78.54" in r["reply"]


def test_world_hunger_structured_plan():
    r = w.EnhancedAUPRSystem().solve_problem(
        "How do we solve world hunger?")
    assert "Comprehensive Strategy" in r["integrated_solution"]
    assert r["confidence"] > 0.5
    assert r["auto_send"] is False and r["network"] is False


def test_ethics_meaning_attached():
    r = w.EnhancedAUPRSystem().solve_problem(
        "What should we do, is it ethical?")
    resp = next(iter(r["component_solutions"].values()))
    assert "ethics_evaluation" in resp
    assert "meaning_analysis" in resp


def test_knowledge_exchange_and_entanglements():
    s = w.EnhancedAUPRSystem()
    items = s.knowledge_exchange.subscribe(domains=["ethics"])
    assert items
    assert isinstance(s.knowledge_exchange.suggest_entanglements(), list)


def test_saom_proposals_await_doug():
    s = w.EnhancedAUPRSystem()
    s.saom_module.register_component("lonely", "test")
    arch = s.saom_module.analyze_architecture()
    opps = [o for o in arch["optimization_opportunities"]
            if o["component_id"] == "lonely"]
    assert opps and opps[0]["status"] == "awaiting_doug"
    assert opps[0]["auto_merge"] is False


def test_benchmark_honest():
    b = w.benchmark()
    assert b["problems"] == 6
    assert b["aupr_domain_recall"] >= 0.8
    assert "not real-world proof" in b["note"]


def test_chat_command():
    r = chat.handle_message("run aupr: area of a circle with radius 2")
    assert r["ok"] and r["kind"] == "aupr" and "12.57" in r["reply"]
    r2 = chat.handle_message("solve: what law protects human rights?")
    assert r2["ok"] and r2["kind"] == "aupr"
    assert "run aupr:" in chat.handle_message("help")["reply"]


def test_trigger_registry():
    r = triggers.run_trigger("wave35")
    assert r["ok"] and r["result"]["module"] == "aupr2100"
    assert r["auto_merge"] is False and r["network"] is False
