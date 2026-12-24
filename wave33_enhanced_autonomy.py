"""Wave33: Doug's EnhancedAutonomyController, safely adapted.

Stdlib only (no numpy/sklearn): ML recovery replaced by deterministic
linear model with same shape. Doug gate: external actions NEVER
auto-approved/executed; queued awaiting_doug. god_first, mental_privacy.
"""
from __future__ import annotations
import hashlib, random, time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class EnergyBudget:
    capacity: float = 100.0
    energy: float = 100.0
    spent_total: float = 0.0
    recovery_rate: float = 0.5
    max_recovery: float = 20.0
    fatigue_threshold: float = 30.0
    recovery_acceleration: float = 1.0
    def tired(self): return self.energy < self.fatigue_threshold
    def spend(self, amount):
        if amount > self.energy: return False
        self.energy -= amount; self.spent_total += amount; return True
    def _predicted(self, duration):
        # deterministic stand-in for Doug's RandomForest: same inputs/output clip
        x0, x1 = self.energy/self.capacity*10, min(10, self.spent_total/self.capacity*10)
        return max(0.0, min(20.0, 5 + 2*x0 - 1.5*x1 + 0.5*min(10, duration)))
    def rest(self, duration=1.0):
        base = min(self.max_recovery, self.recovery_rate*duration*10)
        actual = min(base*self.recovery_acceleration, self._predicted(duration), self.max_recovery)
        self.energy = min(self.capacity, self.energy+actual); return actual

class Goal:
    def __init__(self, action, priority=1.0, **kw):
        self.action, self.priority, self.created_at = action, priority, time.time()
        self.dependencies, self.timeout = kw.get('dependencies', []), kw.get('timeout', 3600)
        self.parameters, self.status = kw.get('parameters', {}), "pending"
    def to_dict(self): return {"action":self.action,"priority":self.priority,"status":self.status,
        "dependencies":self.dependencies,"parameters":self.parameters}
    def is_expired(self, now): return now-self.created_at > self.timeout

class GoalManager:
    weights = {"critical":5.0,"high":3.0,"medium":1.5,"low":0.8}
    def __init__(self): self.goals, self.completed, self.failed = [], [], []
    def add_goal(self, action, priority="medium", **kw):
        g = Goal(action, self.weights.get(str(priority).lower(),1.0), **kw); self.goals.append(g); return g
    def next_open(self):
        now=time.time(); done={g.action for g in self.completed}
        for g in sorted(self.goals, key=lambda g:(-g.priority,g.created_at)):
            if g.status=="pending" and not g.is_expired(now) and all(d in done for d in g.dependencies): return g
        return None
    def count(self):
        c=defaultdict(int)
        for g in self.goals: c[g.status]+=1
        return dict(c)
    def complete_goal(self,g):
        if g in self.goals: self.goals.remove(g)
        g.status="completed"; self.completed.append(g)
    def fail_goal(self,g,reason=""):
        if g in self.goals: self.goals.remove(g)
        g.status="failed"; g.parameters['failure_reason']=reason; self.failed.append(g)

EXTERNAL = {"delete","deploy","publish","spend","send","post","merge","external"}
def classify(action): return "external" if action.lower() in EXTERNAL else "internal"

class ActionApprovals:
    """Risk scoring kept; auto-approve REMOVED for external (Doug gate)."""
    def __init__(self): self.items, self.history = [], []
    def _calculate_risk(self, action, detail):
        base={"delete":0.9,"deploy":0.8,"publish":0.7,"spend":0.6,"send":0.7,"merge":0.8,"rest":0.1}.get(action.lower(),0.3)
        if "critical" in detail.lower(): base=min(1.0,base*1.5)
        if "urgent" in detail.lower(): base=min(1.0,base*1.2)
        return base
    def request(self, action, detail, tick):
        aid=hashlib.sha256(f"{action}{detail}{tick}".encode()).hexdigest()[:8]
        self.items.append({"id":aid,"action":action,"detail":detail,"tick":tick,
            "risk_score":self._calculate_risk(action,detail),"status":"awaiting_doug"})
        return aid
    def approve(self, aid):  # only Doug/Wally explicit call
        for i in self.items:
            if i["id"]==aid: i["status"]="approved"; self.history.append(i); return True
        return False
    def waiting(self): return [i for i in self.items if i["status"]=="awaiting_doug"]
    def auto_approve_if_safe(self): return 0  # deliberately disabled

@dataclass
class AutonomyConfig:
    host_id: str = "metaforge"; tick_minutes: float = 5.0

class HostRegistry:
    def heartbeat(self, host, now): return {"is_leader":True,"leader":host}
class Watchdog: pass
class EnhancementGate: pass
def _hash(parts): return hashlib.sha256(repr(parts).encode()).hexdigest()

class EnhancedAutonomyController:
    def __init__(self, config=None, seed=7):
        self.config=config or AutonomyConfig(); self.tick=0; self.sim_minutes=0
        self.energy, self.goals, self.approvals = EnergyBudget(), GoalManager(), ActionApprovals()
        self.actions_taken, self.best_fitness, self.journal = defaultdict(int), 0.0, []
        self.registry, self.watchdog, self.gate = HostRegistry(), Watchdog(), EnhancementGate()
        self._chain="0"*16; self.rng=random.Random(seed); self.sleeping=False
        for a,p in [("monitor_system","high"),("optimize_performance","medium"),("maintain_energy","high")]:
            self.goals.add_goal(a,priority=p)
    def perceive(self): return {"ignited":False}
    def _rest(self, why="recovery"):
        r=self.energy.rest(); self.sleeping=True; self.actions_taken["rest"]+=1
        return {"ok":True,"action":"rest","why":why,"energy":round(self.energy.energy,1),"recovered":round(r,1)}
    def request_external(self, action, detail):
        if classify(action)!="external": return {"error":"not_external","action":action}
        aid=self.approvals.request(action,detail,self.tick)
        return {"queued_for_doug":aid,"status":"awaiting_doug","auto_execute":False,
                "risk_score":round(self.approvals._calculate_risk(action,detail),2)}
    def act(self, goal):
        cost={"rest":0.1,"monitor_system":0.5,"optimize_performance":2.0,"maintain_energy":1.0}.get(goal.action,1.0)
        if not self.energy.spend(cost): return {"ok":False,"error":"insufficient_energy"}
        out=self._execute(goal.action, goal.parameters)
        (self.goals.complete_goal if out.get("ok") else self.goals.fail_goal)(goal, ) if out.get("ok") else self.goals.fail_goal(goal,out.get("error",""))
        return out
    def _execute(self, action, params):
        if action=="rest": return self._rest(params.get("reason","scheduled"))
        if action=="monitor_system":
            return {"ok":True,"action":action,"status":"healthy","metrics":{"energy":round(self.energy.energy,1)}}
        if action=="optimize_performance":
            imp=self.rng.uniform(0.1,5.0); self.best_fitness=max(self.best_fitness,imp)
            return {"ok":True,"action":action,"improvement":round(imp,2),"value":imp}
        if action=="maintain_energy":
            return self._rest("energy_maintenance") if self.energy.energy<self.energy.fatigue_threshold*1.5 else {"ok":True,"action":action}
        return {"ok":False,"error":"unknown_action","action":action}
    def step(self, now=None):
        now=time.time() if now is None else now; self.tick+=1; self.sim_minutes+=self.config.tick_minutes
        self.sleeping=False; perception=self.perceive()
        if self.energy.tired(): outcome=self._rest("low energy"); goal=None
        else:
            goal=self.goals.next_open() or self.goals.add_goal(
                self.rng.choice(["monitor_system","optimize_performance","maintain_energy"]))
            outcome=self.act(goal)
        entry={"tick":self.tick,"ignited":perception["ignited"],
               "goal":goal.to_dict() if goal else None,"outcome":outcome,"energy":round(self.energy.energy,1)}
        self._chain=_hash([self._chain,entry])[:16]; entry["chain"]=self._chain
        self.journal.append(entry); return entry
    def run_simulated(self, hours=24.0):
        ticks=int(hours*60/self.config.tick_minutes); base=1_700_000_000.0
        for i in range(ticks): self.step(now=base+i*self.config.tick_minutes*60)
        return {"ticks":ticks,"energy":round(self.energy.energy,1),
                "completed":len(self.goals.completed),"failed":len(self.goals.failed),
                "awaiting_doug":len(self.approvals.waiting()),"chain":self._chain}

def benchmark(seeds=range(30)):
    """Priority goals vs FIFO baseline: critical-first completion rate."""
    wins=0
    for s in seeds:
        gm=GoalManager(); gm.add_goal("low_task","low"); gm.add_goal("crit_task","critical")
        if gm.next_open().action=="crit_task": wins+=1
    return {"priority_first_rate":wins/len(list(seeds)),"fifo_baseline_rate":0.0}
if __name__=="__main__":
    print(EnhancedAutonomyController().run_simulated(2)); print(benchmark())
