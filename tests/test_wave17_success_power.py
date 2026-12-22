import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from wave17_success_power import (GoalDecomposer, ResourceAllocator, Task,
    RiskOpportunityScanner, ResilienceFailover, Home, FailureLearner,
    SuccessEngine, benchmark)

class TestWave17(unittest.TestCase):
    def test_mission_template_ready_and_critical_path(self):
        g = GoalDecomposer().mission_template()
        ready = {m.id for m in g.ready()}
        assert "evidence" in ready and "support" in ready and "public" not in ready
        cost, path = g.critical_path()
        assert cost > 0 and path[-1] in ("public", "followup")

    def test_progress(self):
        g = GoalDecomposer().mission_template()
        assert g.progress() == 0
        g.milestones["evidence"].done = True
        assert 0 < g.progress() < 1
        assert "records" in {m.id for m in g.ready()}

    def test_allocator_beats_or_ties_greedy_and_respects_budget(self):
        tasks = [Task("a", 10, 6), Task("b", 9, 5), Task("c", 9, 5), Task("d", 1, 1)]
        a = ResourceAllocator()
        p, g = a.plan(tasks, 10), a.greedy(tasks, 10)
        assert p["cost"] <= 10 and p["value"] >= g["value"] and p["value"] == 18

    def test_allocator_deps_closure(self):
        tasks = [Task("base", 5, 4), Task("top", 20, 4, ("base",))]
        p = ResourceAllocator().plan(tasks, 8)
        assert set(p["selected"]) == {"base", "top"} and p["cost"] == 8

    def test_scanner(self):
        s = RiskOpportunityScanner().scan([
            {"name": "win", "impact": 0.9, "probability": 0.8},
            {"name": "loss", "impact": -0.9, "probability": 0.8},
            {"name": "meh", "impact": 0.1, "probability": 0.1}])
        kinds = {x["name"]: x["kind"] for x in s}
        assert kinds == {"win": "opportunity", "loss": "risk", "meh": "watch"}

    def test_failover_routes_around_dead_home(self):
        fo = ResilienceFailover([Home("a", 10), Home("b", 10)])
        fo.fail("a")
        r = fo.route(8)
        assert r["placed"] == 8 and "a" not in r["assignments"]
        assert fo.availability() == 0.5
        fo.recover("a"); assert fo.availability() == 1.0

    def test_failover_unplaced_when_capacity_short(self):
        fo = ResilienceFailover([Home("a", 5)])
        assert fo.route(9)["unplaced"] == 4

    def test_learner_learns_best_and_records_lessons(self):
        l = FailureLearner(["x", "y"])
        for _ in range(20):
            l.record("x", True); l.record("y", False, lesson="y fails")
        assert l.choose() == "x" and l.mean("x") > l.mean("y")
        assert len(l.lessons) == 20

    def test_engine_kpi_and_tick_gates(self):
        e = SuccessEngine()
        k = e.kpi_dashboard()
        assert k["god_first"] and k["mental_privacy"]
        assert k["auto_send"] is False and k["auto_deploy"] is False and k["deploy_key"] == "Doug"
        assert k["home_availability"] == 1.0
        t = e.tick(signals=[{"name": "s", "impact": 1, "probability": 1}])
        assert t["hash"] and t["plan"]["cost"] <= 12

    def test_benchmark_planner_and_ucb_positive(self):
        b = benchmark(seeds=20)
        assert b["planner_vs_greedy"]["mean"] >= 0
        assert b["ucb_vs_random"]["mean"] > 0
        assert b["failover_vs_single"]["mean"] > 0

if __name__ == "__main__": unittest.main()
