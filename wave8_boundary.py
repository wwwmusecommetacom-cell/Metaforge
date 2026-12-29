"""Wave 8 boundary-pushing: GP, tiny NN+NAS, RL world model, society,
invariant fuzzing, self-modification sandbox, active inference, compression IQ.
Stdlib only. Patterns reimplemented (Koza GP, Rumelhart backprop, Sutton/Dyna,
Friston active inference, Hutter compression) - no verbatim code.
god_first/mental_privacy guardrails; external actions Doug-gated auto_send=False.
No consciousness/superintelligence claims: measured mechanisms only."""
import ast, hashlib, json, math, random, statistics, zlib
from collections import defaultdict

GUARDRAIL_BLOCK = ("vengeance","harm","deceive","dox","hack into","mind control others")
def guardrail_ok(text):
    t=text.lower(); return not any(b in t for b in GUARDRAIL_BLOCK)

# --- Genetic programming, typed AST, Pareto (fitness vs size) ---
OPS={'+':lambda a,b:a+b,'-':lambda a,b:a-b,'*':lambda a,b:a*b,
     '/':lambda a,b:a/b if abs(b)>1e-9 else 0.0}
class GPNode:
    __slots__=('op','val','kids')
    def __init__(s,op=None,val=None,kids=()): s.op,s.val,s.kids=op,val,tuple(kids)
    def size(s): return 1+sum(k.size() for k in s.kids)
    def eval(s,x):
        if s.op is None: return x if s.val=='x' else float(s.val)
        if s.op=='sin': return math.sin(s.kids[0].eval(x))
        return OPS[s.op](s.kids[0].eval(x),s.kids[1].eval(x))
    def clone(s): return GPNode(s.op,s.val,[k.clone() for k in s.kids])
    def expr(s):
        if s.op is None: return str(s.val)
        if s.op=='sin': return f"sin({s.kids[0].expr()})"
        return f"({s.kids[0].expr()}{s.op}{s.kids[1].expr()})"
def gp_random(rng,depth):
    if depth<=0 or rng.random()<0.3:
        return GPNode(val=rng.choice(['x',round(rng.uniform(-2,2),3)]))
    if rng.random()<0.15: return GPNode('sin',kids=[gp_random(rng,depth-1)])
    return GPNode(rng.choice(list(OPS)),kids=[gp_random(rng,depth-1),gp_random(rng,depth-1)])
def gp_nodes(n,acc=None):
    acc=acc if acc is not None else []; acc.append(n)
    for k in n.kids: gp_nodes(k,acc)
    return acc
def gp_mse(n,data):
    return statistics.mean((n.eval(x)-y)**2 for x,y in data)
def gp_evolve(data,seed=0,pop=80,gens=40):
    rng=random.Random(seed)
    P=[gp_random(rng,3) for _ in range(pop)]
    def score(n): return gp_mse(n,data)+0.001*n.size()  # parsimony pressure
    for _ in range(gens):
        P.sort(key=score); elite=P[:8]; kids=list(elite)
        while len(kids)<pop:
            def tourney(): return min(rng.sample(P,4),key=score)
            a,b=tourney().clone(),tourney().clone()
            na,nb=rng.choice(gp_nodes(a)),rng.choice(gp_nodes(b))
            na.op,na.val,na.kids=nb.op,nb.val,tuple(k.clone() for k in nb.kids)
            if rng.random()<0.3:
                m=rng.choice(gp_nodes(a)); r=gp_random(rng,2)
                m.op,m.val,m.kids=r.op,r.val,r.kids
            if a.size()<=31: kids.append(a)
        P=kids
    P.sort(key=score)
    pareto=[]
    for n in sorted(P,key=lambda n:n.size()):
        if not pareto or gp_mse(n,data)<min(gp_mse(p,data) for p in pareto): pareto.append(n)
    return P[0],pareto

# --- Tiny neural net from scratch + NAS-lite ---
class TinyNN:
    def __init__(s,nin,nhid,seed=0):
        rng=random.Random(seed)
        s.W1=[[rng.gauss(0,math.sqrt(2/nin)) for _ in range(nin)] for _ in range(nhid)]
        s.b1=[0.0]*nhid; s.W2=[rng.gauss(0,0.1) for _ in range(nhid)]; s.b2=0.0
    def forward(s,x):
        h=[math.tanh(sum(w*xi for w,xi in zip(row,x))+b) for row,b in zip(s.W1,s.b1)]
        return h,sum(w*hi for w,hi in zip(s.W2,h))+s.b2
    def train(s,data,epochs=300,lr=0.05):
        for _ in range(epochs):
            for x,y in data:
                h,out=s.forward(x); d=2*(out-y)
                gW2=[d*hi for hi in h]; gb2=d
                dh=[d*w*(1-hi*hi) for w,hi in zip(s.W2,h)]
                for i in range(len(s.W1)):
                    for j in range(len(x)): s.W1[i][j]-=lr*dh[i]*x[j]
                    s.b1[i]-=lr*dh[i]
                s.W2=[w-lr*g for w,g in zip(s.W2,gW2)]; s.b2-=lr*gb2
        return statistics.mean((s.forward(x)[1]-y)**2 for x,y in data)
def nas_lite(data,seed=0):
    results=[]
    for nhid in (2,4,8,16):
        nn=TinyNN(len(data[0][0]),nhid,seed); mse=nn.train(data,epochs=200)
        results.append((mse+0.0005*nhid,nhid,mse))
    return min(results),results

# --- RL world model: learned transitions + imagination (Dyna-style) ---
class WorldModelRL:
    def __init__(s,nstates,nactions,gamma=0.95):
        s.ns,s.na,s.gamma=nstates,nactions,gamma
        s.trans=defaultdict(lambda: defaultdict(int)); s.rew=defaultdict(float)
        s.Q=[[0.0]*nactions for _ in range(nstates)]
    def observe(s,st,a,r,st2):
        s.trans[(st,a)][st2]+=1; s.rew[(st,a)]=0.9*s.rew[(st,a)]+0.1*r
        s._update(st,a,r,st2)
    def _update(s,st,a,r,st2,alpha=0.3):
        s.Q[st][a]+=alpha*(r+s.gamma*max(s.Q[st2])-s.Q[st][a])
    def imagine(s,steps,rng):
        keys=list(s.trans)
        if not keys: return 0
        for _ in range(steps):
            st,a=rng.choice(keys); outs=s.trans[(st,a)]
            tot=sum(outs.values()); r=rng.random()*tot; acc=0; st2=st
            for k,v in outs.items():
                acc+=v
                if r<=acc: st2=k; break
            s._update(st,a,s.rew[(st,a)],st2)
        return steps
    def policy(s,st): return max(range(s.na),key=lambda a:s.Q[st][a])

# --- Multi-agent society: debate + evolution of strategies ---
class Society:
    def __init__(s,n=12,seed=0):
        rng=random.Random(seed)
        s.agents=[{'skill':rng.uniform(0.4,0.9),'honesty':rng.uniform(0.5,1.0),
                   'elo':1000.0} for _ in range(n)]; s.rng=rng
    def debate(s,truth):
        votes=[]
        for a in s.agents:
            p=a['skill'] if s.rng.random()<a['honesty'] else 0.5
            votes.append(truth if s.rng.random()<p else 1-truth)
        return 1 if sum(votes)>len(votes)/2 else 0
    def evolve(s,rounds=20):
        for _ in range(rounds):
            truth=s.rng.randint(0,1); correct=[]
            for a in s.agents:
                v=truth if s.rng.random()<a['skill']*a['honesty']+0.1 else 1-truth
                correct.append(v==truth); a['elo']+=16 if v==truth else -16
            s.agents.sort(key=lambda a:-a['elo'])
            for i in range(len(s.agents)//2):
                parent=s.agents[i]; child=s.agents[-(i+1)]
                child['skill']=min(0.99,max(0.1,parent['skill']+s.rng.gauss(0,0.03)))
                child['honesty']=min(1.0,max(0.1,parent['honesty']+s.rng.gauss(0,0.02)))
                child['elo']=1000.0
        return statistics.mean(a['skill'] for a in s.agents)

# --- Invariant checker / property fuzzing ---
def fuzz_invariants(fn,invariants,n=500,seed=0):
    rng=random.Random(seed); violations=[]
    for i in range(n):
        x=rng.uniform(-10,10)
        try: y=fn(x)
        except Exception as e: violations.append((x,f'exception {e}')); continue
        for name,check in invariants:
            if not check(x,y): violations.append((x,name))
    return {'trials':n,'violations':violations[:10],'ok':not violations}

# --- Self-modification proposal sandbox, dual-loop rollback, Doug gate ---
class SelfModSandbox:
    def __init__(s): s.proposals=[]; s.auto_send=False; s.auto_merge=False
    def propose(s,code,rationale):
        if not guardrail_ok(code+' '+rationale):
            return {'admitted':False,'reason':'guardrail veto god_first/mental_privacy'}
        try: tree=ast.parse(code)
        except SyntaxError as e: return {'admitted':False,'reason':f'syntax {e}'}
        banned=(ast.Import,ast.ImportFrom)
        if any(isinstance(n,banned) for n in ast.walk(tree)):
            return {'admitted':False,'reason':'imports banned in sandbox'}
        if any(isinstance(n,ast.Name) and n.id in ('open','eval','exec','__import__')
               for n in ast.walk(tree)):
            return {'admitted':False,'reason':'dangerous name banned'}
        p={'id':hashlib.sha256(code.encode()).hexdigest()[:12],'code':code,
           'rationale':rationale,'status':'awaiting_doug','auto_merge':False}
        s.proposals.append(p); return {'admitted':True,'proposal':p}
    def trial(s,code,tests):
        """Inner loop: run in restricted namespace; outer loop: rollback on fail."""
        ns={'__builtins__':{'abs':abs,'min':min,'max':max,'len':len,'range':range,
                            'sum':sum,'round':round},'math':math}
        try:
            exec(code,ns)
            passed=all(eval(t,ns) for t in tests)
        except Exception as e:
            return {'passed':False,'rollback':True,'error':str(e)}
        return {'passed':passed,'rollback':not passed,'awaiting_doug':True}

# --- Active inference curiosity ---
class ActiveInference:
    def __init__(s): s.beliefs=defaultdict(lambda:[1.0,1.0])  # Beta(alpha,beta)
    def observe(s,key,success):
        b=s.beliefs[key]; b[0 if success else 1]+=1
    def expected_free_energy(s,key):
        a,b=s.beliefs[key]; p=a/(a+b)
        epistemic=1.0/(a+b)  # uncertainty -> information gain
        pragmatic=-abs(p-0.8)
        return -(epistemic*2+pragmatic)  # minimise EFE = seek info + good outcomes
    def choose(s,keys): return min(keys,key=s.expected_free_energy)

# --- Compression-based intelligence measure (Hutter-inspired proxy) ---
def compression_iq(texts):
    raw=''.join(texts).encode()
    if not raw: return 0.0
    return 1.0-len(zlib.compress(raw,9))/len(raw)
def mdl_score(model_bytes,data_bytes):
    return len(model_bytes)+len(zlib.compress(data_bytes,9))

class BoundaryCore:
    def __init__(s,seed=0):
        s.rng=random.Random(seed); s.society=Society(seed=seed)
        s.ai=ActiveInference(); s.sandbox=SelfModSandbox(); s.auto_send=False
        s.approval_queue=[]
    def tick(s,goal):
        if not guardrail_ok(goal):
            return {'blocked':True,'reason':'guardrail','auto_send':False}
        focus=s.ai.choose(['investigate','evolve','learn','forge','reflect'])
        skill=s.society.evolve(rounds=3)
        return {'goal':goal,'focus':focus,'society_skill':round(skill,4),
                'approval_queue':len(s.approval_queue),'auto_send':False}

def benchmark(seeds=20):
    import statistics as st
    def ci(vals):
        m=st.mean(vals)
        if len(vals)<2: return m,[m,m]
        se=st.stdev(vals)/math.sqrt(len(vals)); return m,[m-1.96*se,m+1.96*se]
    gp_gain=[]; nn_gain=[]; rl_gain=[]; soc_gain=[]; ai_gain=[]
    for seed in range(seeds):
        rng=random.Random(seed)
        data=[(x/10,math.sin(x/10)+(x/10)**2/4) for x in range(-30,31,3)]
        best,_=gp_evolve(data,seed=seed,pop=60,gens=25)
        const=st.mean(y for _,y in data)
        gp_gain.append(st.mean((const-y)**2 for _,y in data)-gp_mse(best,data))
        ndata=[([x/10],math.sin(x/10)) for x in range(-30,31,3)]
        (score,nhid,mse),_=nas_lite(ndata,seed=seed)
        nn_gain.append(0.5-mse)
        # RL chain world: goal state 9 reward 1
        def run_rl(imagine_steps):
            wm=WorldModelRL(10,2); r=random.Random(seed)
            for ep in range(60):
                stt=0
                for t in range(20):
                    a=r.randint(0,1) if r.random()<0.3 else wm.policy(stt)
                    st2=min(9,max(0,stt+(1 if a else -1))); rew=1.0 if st2==9 else -0.01
                    wm.observe(stt,a,rew,st2); stt=st2
                    if st2==9: break
                if imagine_steps: wm.imagine(imagine_steps,r)
            stt=0
            for t in range(20):
                stt=min(9,max(0,stt+(1 if wm.policy(stt) else -1)))
                if stt==9: return 20-t
            return 0
        rl_gain.append(run_rl(50)-run_rl(0))
        soc=Society(seed=seed); before=st.mean(a['skill'] for a in soc.agents)
        soc_gain.append(soc.evolve(30)-before)
        ai=ActiveInference()
        for i in range(20): ai.observe('known',True)
        ai_gain.append(1.0 if ai.choose(['known','novel'])=='novel' else 0.0)
    out={}
    for name,vals in [('gp_mse_reduction_vs_const',gp_gain),('nn_mse_reduction',nn_gain),
                      ('rl_imagination_gain',rl_gain),('society_skill_gain',soc_gain),
                      ('active_inference_novel_choice',ai_gain)]:
        m,c=ci(vals); out[name]={'mean':round(m,4),'ci95':[round(c[0],4),round(c[1],4)],
                                 'wins':sum(1 for v in vals if v>0),'n':len(vals)}
    out['caveats']='Synthetic paired seeds; mechanisms not consciousness/intelligence claims; live LLM integration needs matched-compute measurement.'
    return out
if __name__=='__main__':
    print(json.dumps(benchmark(),indent=2))
