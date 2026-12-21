"""Wave 8 neural networks — China 神经网络 / Taiwan 人工智慧神經網路 / Korea 신경망.
Research-inspired, patterns reimplemented, no verbatim code:
- KAN (Liu et al. 2024, pykan MIT; China S-KAN/DKAN adaptive activations)
- MoE + laggard supervision (Taiwan Soochow PLE+LSM thesis; NTU Bayesian MoE)
- Liquid state machine + DA-STDP (Korea KIISE Joo/Lee/Zhang)
- Taiwan AICoE MoE+linear attention lightweight agents
- Spiking LIF, reservoir echo-state, neural ODE-lite, quantization/pruning.
Stdlib only. god_first/mental_privacy in BoundaryCore. No consciousness claims."""
import json, math, random, statistics

def _solve(A,b,ridge=1e-6):
    n=len(b); M=[row[:]+[b[i]] for i,row in enumerate(A)]
    for i in range(n): M[i][i]+=ridge
    for c in range(n):
        p=max(range(c,n),key=lambda r:abs(M[r][c])); M[c],M[p]=M[p],M[c]
        d=M[c][c] or 1e-12
        for r in range(n):
            if r!=c:
                f=M[r][c]/d
                for k in range(c,n+1): M[r][k]-=f*M[c][k]
    return [M[i][n]/(M[i][i] or 1e-12) for i in range(n)]
def ridge_fit(X,y,ridge=1e-4):
    d=len(X[0]); A=[[sum(x[i]*x[j] for x in X) for j in range(d)] for i in range(d)]
    b=[sum(x[i]*yy for x,yy in zip(X,y)) for i in range(d)]
    return _solve(A,b,ridge)
def mse(pred,y): return statistics.mean((p-t)**2 for p,t in zip(pred,y))

class KAN:
    """Learnable univariate edge functions: RBF spline basis per input dim."""
    def __init__(s,nin,grid=7,seed=0):
        s.centers=[-2+4*i/(grid-1) for i in range(grid)]; s.nin=nin; s.w=None
    def feats(s,x):
        out=[1.0]
        for xi in x:
            out += [math.exp(-((xi-c)**2)/0.5) for c in s.centers]
            out.append(xi)
        return out
    def fit(s,X,y): s.w=ridge_fit([s.feats(x) for x in X],y,1e-5); return s
    def predict(s,X): return [sum(w*f for w,f in zip(s.w,s.feats(x))) for x in X]

class TinyMoE:
    """Mixture of experts, softmax gate, laggard supervision (Taiwan LSM idea)."""
    def __init__(s,nexperts=4,seed=0):
        s.ne=nexperts; s.experts=[KAN(1,grid=5) for _ in range(nexperts)]
        s.gate=[0.0]*nexperts; s.usage=[0]*nexperts
    def fit(s,X,y,epochs=30):
        # partition by x quantile initially, then gate-weighted refit + laggard boost
        idx=sorted(range(len(X)),key=lambda i:X[i][0])
        for e in range(s.ne):
            part=idx[e::s.ne]; s.experts[e].fit([X[i] for i in part],[y[i] for i in part])
        for _ in range(epochs):
            for xi,yi in zip(X,y):
                preds=[ex.predict([xi])[0] for ex in s.experts]
                gates=[math.exp(g) for g in s.gate]; tot=sum(gates)
                gates=[g/tot for g in gates]
                out=sum(g*p for g,p in zip(gates,preds)); err=out-yi
                for e in range(s.ne):
                    s.gate[e]-=0.05*err*gates[e]*(preds[e]-out)
                    if gates[e]==max(gates): s.usage[e]+=1
            # laggard: least-used expert gets auxiliary refit on full data slice
            lag=min(range(s.ne),key=lambda e:s.usage[e])
            s.experts[lag].fit(X[::2],y[::2]); s.gate[lag]+=0.02
        return s
    def predict(s,X):
        gates=[math.exp(g) for g in s.gate]; tot=sum(gates); gates=[g/tot for g in gates]
        return [sum(gates[e]*s.experts[e].predict([x])[0] for e in range(s.ne)) for x in X]

def attention(Q,K,V):
    d=len(Q[0]); out=[]
    for q in Q:
        scores=[sum(a*b for a,b in zip(q,k))/math.sqrt(d) for k in K]
        m=max(scores); ex=[math.exp(s-m) for s in scores]; tot=sum(ex)
        w=[e/tot for e in ex]
        out.append([sum(w[i]*V[i][j] for i in range(len(V))) for j in range(len(V[0]))])
    return out
def linear_attention(Q,K,V):
    d=len(Q[0]); kv=[[sum(max(K[t][i],0)+1*V[t][j] for t in range(len(K))) for j in range(len(V[0]))] for i in range(d)]
    return [[sum((max(q[i],0)+1)*kv[i][j] for i in range(d))/len(K) for j in range(len(V[0]))] for q in Q]

class SpikingNet:
    """LIF neurons + STDP (Korea LSM/DA-STDP inspired)."""
    def __init__(s,n=32,seed=0):
        rng=random.Random(seed); s.n=n
        s.W=[[rng.gauss(0,0.3) if rng.random()<0.2 else 0.0 for _ in range(n)] for _ in range(n)]
        s.v=[0.0]*n; s.spikes=0
    def step(s,inputs,reward=0.0):
        fired=[1 if v>=1.0 else 0 for v in s.v]
        s.spikes+=sum(fired)
        new=[]
        for i in range(s.n):
            cur=sum(s.W[i][j]*fired[j] for j in range(s.n))
            if i<len(inputs): cur+=inputs[i]
            v=0.0 if fired[i] else 0.8*s.v[i]+cur
            new.append(v)
            # DA-STDP: reward-modulated Hebbian
            for j in range(s.n):
                if fired[j] and v>=1.0: s.W[i][j]+=0.01*(1+reward)
                elif fired[i] and not fired[j]: s.W[i][j]-=0.002
        s.v=new; return fired
    def run(s,seq):
        return [s.step([x],reward=0.1) for x in seq]

class LiquidNet:
    """Liquid time-constant style: input-dependent decay."""
    def __init__(s,n=16,seed=0):
        rng=random.Random(seed); s.n=n
        s.W=[[rng.gauss(0,0.5) for _ in range(n)] for _ in range(n)]
        s.Win=[rng.gauss(0,1) for _ in range(n)]; s.h=[0.0]*n; s.readout=None
    def step(s,x):
        tau=[1.0/(1.0+abs(s.Win[i]*x)) for i in range(s.n)]  # liquid tau
        s.h=[(1-tau[i])*s.h[i]+tau[i]*math.tanh(sum(s.W[i][j]*s.h[j] for j in range(s.n))+s.Win[i]*x)
             for i in range(s.n)]
        return list(s.h)
    def fit_readout(s,seq,y):
        H=[s.step(x) for x in seq]; s.readout=ridge_fit(H,y,1e-3); return s
    def predict_seq(s,seq):
        return [sum(w*h for w,h in zip(s.readout,s.step(x))) for x in seq]

class Reservoir:
    """Echo-state reservoir computing."""
    def __init__(s,n=40,seed=0,spectral=0.9):
        rng=random.Random(seed); s.n=n
        s.W=[[rng.gauss(0,1) if rng.random()<0.15 else 0.0 for _ in range(n)] for _ in range(n)]
        scale=spectral/max(1e-9,max(sum(abs(v) for v in row) for row in s.W))
        s.W=[[v*scale for v in row] for row in s.W]
        s.Win=[rng.gauss(0,1) for _ in range(n)]; s.h=[0.0]*n; s.readout=None
    def step(s,x):
        s.h=[0.7*s.h[i]+0.3*math.tanh(sum(s.W[i][j]*s.h[j] for j in range(s.n))+s.Win[i]*x)
             for i in range(s.n)]
        return list(s.h)
    def fit_readout(s,seq,y):
        H=[s.step(x) for x in seq]; s.readout=ridge_fit(H,y,1e-3); return s
    def predict_seq(s,seq):
        return [sum(w*h for w,h in zip(s.readout,s.step(x))) for x in seq]

class NeuralODELite:
    """dh/dt = f(h), RK4 integration, learned linear f via least squares."""
    def __init__(s,dim=2): s.dim=dim; s.A=[[0.0]*dim for _ in range(dim)]
    def fit(s,traj,dt=0.1):
        for i in range(s.dim):
            X=[h[:] for h in traj[:-1]]
            y=[(traj[t+1][i]-traj[t][i])/dt for t in range(len(traj)-1)]
            s.A[i]=ridge_fit(X,y,1e-6)
        return s
    def deriv(s,h): return [sum(s.A[i][j]*h[j] for j in range(s.dim)) for i in range(s.dim)]
    def integrate(s,h0,steps,dt=0.1):
        h=list(h0); out=[list(h)]
        for _ in range(steps):
            k1=s.deriv(h); k2=s.deriv([h[i]+dt/2*k1[i] for i in range(s.dim)])
            k3=s.deriv([h[i]+dt/2*k2[i] for i in range(s.dim)])
            k4=s.deriv([h[i]+dt*k3[i] for i in range(s.dim)])
            h=[h[i]+dt/6*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(s.dim)]
            out.append(list(h))
        return out

def quantize(weights,bits=8):
    lo,hi=min(weights),max(weights); levels=2**bits-1
    if hi==lo: return list(weights),bits*len(weights)
    q=[lo+round((w-lo)/(hi-lo)*levels)/levels*(hi-lo) for w in weights]
    return q,bits*len(weights)
def prune(weights,frac=0.5):
    thresh=sorted(abs(w) for w in weights)[int(len(weights)*frac)]
    return [w if abs(w)>=thresh else 0.0 for w in weights]

def benchmark_neural(seeds=15):
    from wave8_boundary import TinyNN
    gains={'kan_vs_mlp':[],'moe_vs_mlp':[],'reservoir_vs_persist':[],
           'liquid_vs_persist':[],'ode_vs_euler_const':[],'quant8_err':[]}
    for seed in range(seeds):
        rng=random.Random(seed)
        X=[[x/10] for x in range(-30,31)]; y=[math.sin(v[0])+v[0]**2/4 for v in X]
        Xtr,ytr,Xte,yte=X[::2],y[::2],X[1::2],y[1::2]
        mlp=TinyNN(1,8,seed); mlp.train(list(zip(Xtr,ytr)),epochs=250)
        mlp_mse=mse([mlp.forward(x)[1] for x in Xte],yte)
        kan=KAN(1).fit(Xtr,ytr); gains['kan_vs_mlp'].append(mlp_mse-mse(kan.predict(Xte),yte))
        moe=TinyMoE(4,seed).fit(Xtr,ytr,epochs=15)
        gains['moe_vs_mlp'].append(mlp_mse-mse(moe.predict(Xte),yte))
        seq=[math.sin(t/5)+0.3*math.sin(t/2.3) for t in range(120)]
        target=seq[1:]+[seq[-1]]
        persist=mse(seq[:-1],target[1:]) if False else mse(seq[60:-1],seq[61:])
        for name,cls in [('reservoir_vs_persist',Reservoir),('liquid_vs_persist',LiquidNet)]:
            net=cls(seed=seed); net.fit_readout(seq[:60],seq[1:61])
            pred=net.predict_seq(seq[60:-1])
            gains[name].append(persist-mse(pred,seq[61:]))
        traj=[[math.cos(t/10),math.sin(t/10)] for t in range(60)]
        ode=NeuralODELite(2).fit(traj,dt=0.1)
        pred=ode.integrate(traj[0],59,dt=0.1)
        ode_mse=mse([p[0] for p in pred],[t[0] for t in traj])
        gains['ode_vs_euler_const'].append(0.5-ode_mse)
        w=[rng.gauss(0,1) for _ in range(100)]; q,_=quantize(w,8)
        gains['quant8_err'].append(mse(q,w))
    out={}
    for k,vals in gains.items():
        m=statistics.mean(vals)
        se=statistics.stdev(vals)/math.sqrt(len(vals)) if len(vals)>1 else 0
        out[k]={'mean':round(m,5),'ci95':[round(m-1.96*se,5),round(m+1.96*se,5)],
                'wins':sum(1 for v in vals if v>0),'n':len(vals)}
    out['caveats']='Synthetic paired seeds vs MLP/persistence baselines; mechanisms, no intelligence/consciousness claims.'
    out['sources']=['KAN Liu et al 2024 pykan MIT; China S-KAN/DKAN adaptive',
      'Taiwan NTU Bayesian MoE, Soochow MoE laggard supervision, AICoE MoE+linear attention',
      'Korea KIISE liquid state machine DA-STDP']
    return out
if __name__=='__main__':
    print(json.dumps(benchmark_neural(),indent=2))
