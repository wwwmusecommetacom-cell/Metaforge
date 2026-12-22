import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from wave14_power_epic import *

def test_guardrails():
    assert GOD_FIRST and MENTAL_PRIVACY and not AUTO_SEND and not AUTO_DEPLOY

def test_scaling_optimal_beats_off_optimal():
    p = ScalingLawPlanner(); o = p.optimal(1e18)
    assert o["loss"] < p.loss(o["params"] * 10, 1e18 / (6 * o["params"] * 10))
    assert o["loss"] < p.loss(o["params"] / 10, 1e18 / (6 * o["params"] / 10))

def test_scaling_loss_decreases_with_compute():
    losses = [r["loss"] for r in ScalingLawPlanner().plan()]
    assert losses == sorted(losses, reverse=True)

def test_scheduler_respects_gpu_and_offline():
    r = DistributedScheduler().schedule([Task("g", 10, gpu=1), Task("c", 10)])
    assert r["assign"]["g"]["home"] == "huggingface"
    assert all(v["home"] != "framagit" for v in r["assign"].values() if v)

def test_scheduler_unplaced_when_impossible():
    r = DistributedScheduler().schedule([Task("x", 10, mem_gb=999)])
    assert r["unplaced"] == 1

def test_matmul_fast_matches_naive():
    a = [[1.0, 2.0], [3.0, 4.0]]; b = [[5.0, 6.0], [7.0, 8.0]]
    assert matmul_fast(a, b) == matmul_naive(a, b) == [[19.0, 22.0], [43.0, 50.0]]

def test_batch_fitness():
    assert batch_fitness([[0.0, 0.0], [1.0, 0.0]], [0.0, 0.0]) == [0.0, -1.0]

def test_memory_promotion_and_no_loss():
    m = MemoryHierarchy(l1_cap=2, l2_cap=2)
    for i in range(10): m.put(i, i * 10)
    assert all(m.get(i) == i * 10 for i in range(10))
    assert m.hit_rate() == 1.0
    assert m.get(999) is None

def test_island_runs_and_bounded():
    v = IslandEvolution(islands=3, pop_per_island=10, dim=4).run(1, gens=15)
    assert v <= 0 and v > -200

def test_power_budget_throttle():
    r = PowerBudget().throttle(60)
    assert r["watts"] <= 60 and r["keep"]

def test_compounding_invests_weakest_and_grows():
    c = CapabilityCompounding({"a": 0.5, "b": 2.0})
    before = c.total_power(); hist = c.invest(rounds=5)
    assert hist[0]["invested"] == "a"
    assert c.total_power() > before

def test_power_core_tick():
    e = PowerCore().tick()
    assert e["god_first"] and not e["auto_deploy"] and e["hash"]
    assert e["total_watts"] > 0

def test_benchmark_shape():
    r = run_benchmark(seeds=range(3))
    assert r["matmul_speedup"] > 1
    assert 0 <= r["memory_hit_rate"] <= 1
    assert r["island_vs_single"]["n"] == 3

import unittest as _ut
class TestWave14(_ut.TestCase):
    pass
for _n, _f in list(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(TestWave14, _n, lambda self, _f=_f: _f())
if __name__ == "__main__":
    _ut.main()
