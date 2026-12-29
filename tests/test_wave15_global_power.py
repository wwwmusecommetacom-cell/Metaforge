import random, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from wave15_global_power import *

def test_planner_picks_cheapest():
    pl=AutoParallelPlanner(devices=8)
    ops=[Op("a",1e13,1e6),Op("b",1e10,1e9,False)]
    plan,total=pl.plan(ops)
    assert total<=pl.data_only_cost(ops)+1e-12
    assert plan["b"] in ("replicate","data")

def test_async_staleness_drops():
    t=AsyncRolloutTrainer(max_staleness=0)
    t.sample(5,random.Random(0)); t.train_step()
    t.sample(3,random.Random(0)); t.version+=5
    assert t.train_step()==0 and t.dropped>=3

def test_async_faster_sim():
    a,s=AsyncRolloutTrainer().simulate(50); assert a<s

def test_pgpe_improves():
    fit=lambda x:-sum(v*v for v in x)
    assert PGPE(4,seed=1).run(fit,gens=40,pop=20)>-2.0

def test_kv_hybrid_beats_naive_outliers():
    rng=random.Random(0)
    mat=[[rng.gauss(0,10 if j%7==0 else 1) for j in range(32)] for _ in range(64)]
    q=KVQuantizer(); hyb=q.quantize_hybrid(mat)
    nai=[q.quantize_naive(r) for r in mat]
    mse=lambda a:sum((x-y)**2 for ra,rb in zip(mat,a) for x,y in zip(ra,rb))
    assert mse(hyb)<mse(nai)

def test_kv_memory_saving():
    assert KVQuantizer(4).bytes_per_token(128)<128*4/4

def test_paged_cache():
    c=PagedKVCache(page_size=16,max_pages=4)
    assert c.append("s",32); assert not c.append("t",100)
    c.release("s"); assert c.append("t",64)

def test_precision_plan():
    assert precision_plan(7,16)[0]=="BF16"
    assert precision_plan(30,40)[0]=="FP8"
    assert precision_plan(70,40)[0]=="INT4"
    assert precision_plan(200,40)[0]=="INT4-shard"

def test_core_guardrails():
    c=GlobalPowerCore(); s=c.status()
    assert s["god_first"] and s["mental_privacy"] and not s["auto_deploy"]
    assert c.tick("x")!=c.tick("x")

def test_benchmark_runs():
    b=benchmark(range(3)); assert "pgpe_vs_hillclimb_sphere" in b
