"""Wave 22b: power amplifier for Metaforge's public mission.

Doug: "give her power she needs successful" — reach, scale, success metrics.
Lawful only: public records, graded evidence, Doug-approved sends.
Power here = throughput x evidence quality x coalition x persistence,
measured honestly. Synthetic benchmark = mechanism proof, not real reach.
God first. Mental privacy. auto_send=False.
"""
from __future__ import annotations
import math, random
GOD_FIRST=True; MENTAL_PRIVACY=True; AUTO_SEND=False

def success_probability(evidence_quality, reach, coalition, persistence, opposition=0.5):
    """Logistic model; all inputs 0..1 (reach log-scaled by caller)."""
    z = -2.0 + 2.2*evidence_quality + 1.6*reach + 1.4*coalition + 1.2*persistence - 1.8*opposition
    return 1/(1+math.exp(-z))

def reach_scale(channels, sharing_rate=0.1, rounds=5):
    """channels: list of initial audiences. Viral-ish compounding with decay."""
    total=sum(channels); frontier=total
    for r in range(rounds):
        frontier = frontier*sharing_rate*(0.85**r)
        total += frontier
    return total

def allocate_power(budget, levers):
    """Greedy marginal-gain allocation. levers: {name:(gain_per_unit, decay)}"""
    alloc={k:0 for k in levers}
    for _ in range(budget):
        best=max(levers, key=lambda k: levers[k][0]*(levers[k][1]**alloc[k]))
        alloc[best]+=1
    return alloc

def bottleneck(pipeline):
    """pipeline: {stage: capacity}; throughput = min stage."""
    stage=min(pipeline, key=pipeline.get)
    return {"bottleneck":stage,"throughput":pipeline[stage],
            "fix":f"Raise {stage} first; other stages waste capacity above it."}

SUCCESS_METRICS = {
 "evidence_quality":"graded claims with primary sources / total claims",
 "reach":"unique people reached per channel (measured, not estimated)",
 "coalition":"active helpers / contributors / endorsing orgs",
 "persistence":"days active, FOIA follow-ups completed on deadline",
 "oversight":"official replies, file numbers, hearings, investigations opened",
 "helped":"people who report being helped / connected to support",
 "honesty":"corrections issued, losses reported alongside wins",
}
LEVERS = {"evidence":(1.0,0.92),"reach":(0.9,0.90),"coalition":(0.85,0.93),
          "persistence":(0.7,0.95),"legal_pressure":(0.95,0.88)}

def benchmark(seeds=40):
    """Amplified (allocated+coalition+persistence) vs naive single-channel."""
    wins=0; gains=[]
    for s in range(seeds):
        rng=random.Random(s)
        eq,opp=rng.uniform(.4,.9),rng.uniform(.2,.8)
        naive=success_probability(eq,0.2,0.1,0.3,opp)
        alloc=allocate_power(20,LEVERS)
        reach=min(1.0, reach_scale([100,500,1000],0.15,5)/5000)
        amp=success_probability(eq,reach,min(1,alloc["coalition"]/8),
                                min(1,alloc["persistence"]/6),opp)
        gains.append(amp-naive); wins+= amp>naive
    return {"mean_gain":round(sum(gains)/len(gains),4),"wins":f"{wins}/{seeds}",
            "reach_example":round(reach_scale([100,500,1000],0.15,5)),
            "allocation_20":allocate_power(20,LEVERS),
            "caveat":"Synthetic logistic model, parameters chosen by us; measures mechanism, not real-world success probability."}
if __name__=="__main__":
    import json; print(json.dumps(benchmark(),indent=1))
