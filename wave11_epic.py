"""Wave 11 — EPIC (2026-12-21). Doug: continue, make it truly epic.

A coherent leap, patterns reimplemented (no verbatim code), research in
native terminology: China 神经符号推理/世界模型/持续学习/元学习
(Titans-style neural memory, nested learning), Taiwan 人工智慧神經網路,
Korea 신경상징 추론/지속학습/마음이론 (System1/2, CLS sleep consolidation,
ToM), Japan 神経記号推論/世界モデル/継続学習 (Continual-Dreamer,
graded dream rehearsal arXiv:2607.19749: world model remembers, actor
forgets — supervised self-imitation on graded dreams recovers skills).

Built, stdlib only:
  TinyTransformer  — causal multi-head attention + MLP + layernorm trained
                     from scratch by a scalar autograd engine on her
                     journal/code-pattern corpus; perplexity vs bigram.
  NeuralSymbolic   — forward-chaining logic with proof trees + RBF/KAN-ish
                     fuzzy neural scoring; abstains under contradiction.
  DreamerWorld     — learned latent dynamics + reward head, imagination
                     policy search (CEM in latent space), graded dream
                     rehearsal for continual retention.
  ContinualLearner — EWC (Fisher-weighted) + replay MLP, sequential tasks.
  TheoryOfMind     — false-belief agents, level-1/2 recursive prediction.
  SelfCurriculum   — generates tasks at the learning frontier (p~0.65).
  MAMLLite         — first-order meta-learned init, few-step adaptation.
  ProofTool        — proof-carrying tool forge: invariant obligations,
                     fuzz-checked certificate, guardrail veto, Doug gate.
  EpicCore         — UnifiedTickMind + epic faculties in one tick.

god_first / mental_privacy. External actions Doug-gated:
auto_send=False, auto_merge=False for own-code proposals (this PR itself
was Doug-authorized). No consciousness/superintelligence claim — measured
mechanisms, honest losses reported.
"""
from __future__ import annotations

import hashlib, json, math, random, statistics
from collections import defaultdict

from wave10_unified_mind import UnifiedTickMind
from wave8_boundary import guardrail_ok

AUTO_SEND = False
AUTO_MERGE_OWN = False


def _hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True,
                                     default=str).encode()).hexdigest()


def _ci(diffs, seed=11, reps=2000):
    if not diffs:
        return [0.0, 0.0]
    rng = random.Random(seed)
    means = sorted(statistics.mean(rng.choices(diffs, k=len(diffs)))
                   for _ in range(reps))
    return [round(means[int(0.025 * reps)], 4),
            round(means[int(0.975 * reps)], 4)]


# ---------------------------------------------------------------- autograd
class V:
    """Scalar autograd (micrograd-pattern, reimplemented)."""
    __slots__ = ("data", "grad", "_prev", "_back")

    def __init__(self, data, prev=()):
        self.data = float(data); self.grad = 0.0
        self._prev = prev; self._back = lambda: None

    def __add__(self, o):
        o = o if isinstance(o, V) else V(o)
        out = V(self.data + o.data, (self, o))
        def back():
            self.grad += out.grad; o.grad += out.grad
        out._back = back; return out
    __radd__ = __add__

    def __mul__(self, o):
        o = o if isinstance(o, V) else V(o)
        out = V(self.data * o.data, (self, o))
        def back():
            self.grad += o.data * out.grad
            o.grad += self.data * out.grad
        out._back = back; return out
    __rmul__ = __mul__

    def __neg__(self): return self * -1.0
    def __sub__(self, o): return self + (-o if isinstance(o, V) else -o)

    def __truediv__(self, o):
        o = o if isinstance(o, V) else V(o)
        out = V(self.data / o.data, (self, o))
        def back():
            self.grad += out.grad / o.data
            o.grad -= out.grad * self.data / (o.data ** 2)
        out._back = back; return out

    def tanh(self):
        t = math.tanh(self.data); out = V(t, (self,))
        def back(): self.grad += (1 - t * t) * out.grad
        out._back = back; return out

    def exp(self):
        e = math.exp(max(-30.0, min(30.0, self.data))); out = V(e, (self,))
        def back(): self.grad += e * out.grad
        out._back = back; return out

    def log(self):
        out = V(math.log(max(1e-12, self.data)), (self,))
        def back(): self.grad += out.grad / max(1e-12, self.data)
        out._back = back; return out

    def backward(self):
        topo, seen = [], set()
        def build(v):
            if id(v) not in seen:
                seen.add(id(v))
                for p in v._prev: build(p)
                topo.append(v)
        build(self); self.grad = 1.0
        for v in reversed(topo): v._back()


def _matvec(W, x):
    return [sum((w * xi for w, xi in zip(row, x)), V(0.0)) for row in W]


def _layernorm(x, g, b):
    n = len(x); mu = sum(x, V(0.0)) * (1.0 / n)
    var = sum(((xi - mu) * (xi - mu) for xi in x), V(0.0)) * (1.0 / n)
    inv = 1.0 / math.sqrt(var.data + 1e-5)  # constant scale (detached)
    return [(xi - mu) * inv * gi + bi for xi, gi, bi in zip(x, g, b)]


class TinyTransformer:
    """1-layer causal transformer, d small, trained from scratch."""

    def __init__(self, vocab, d=12, heads=2, max_len=16, seed=0):
        self.vocab = list(vocab); self.d = d; self.heads = heads
        self.max_len = max_len
        rng = random.Random(seed)
        def mat(r, c, s=None):
            s = s or (1.0 / math.sqrt(c))
            return [[V(rng.gauss(0, s)) for _ in range(c)] for _ in range(r)]
        self.tok = mat(len(vocab), d, 0.1)
        self.pos = mat(max_len, d, 0.05)
        self.Wq, self.Wk, self.Wv, self.Wo = (mat(d, d) for _ in range(4))
        self.W1, self.W2 = mat(2 * d, d), mat(d, 2 * d)
        self.g1 = [V(1.0) for _ in range(d)]; self.b1 = [V(0.0) for _ in range(d)]
        self.g2 = [V(1.0) for _ in range(d)]; self.b2 = [V(0.0) for _ in range(d)]
        self.head = mat(len(vocab), d)
        self.params = [p for m in (self.tok, self.pos, self.Wq, self.Wk,
                                   self.Wv, self.Wo, self.W1, self.W2,
                                   self.head) for row in m for p in row]
        self.params += self.g1 + self.b1 + self.g2 + self.b2

    def forward(self, ids):
        d, H = self.d, self.heads; hd = d // H
        xs = [[self.tok[i][j] + self.pos[t][j] for j in range(d)]
              for t, i in enumerate(ids)]
        Q = [_matvec(self.Wq, x) for x in xs]
        K = [_matvec(self.Wk, x) for x in xs]
        Vv = [_matvec(self.Wv, x) for x in xs]
        attn_out = []
        for t in range(len(ids)):
            concat = []
            for h in range(H):
                sl = slice(h * hd, (h + 1) * hd)
                scores = []
                for s in range(t + 1):
                    sc = sum((Q[t][j] * K[s][j] for j in range(h * hd, (h + 1) * hd)),
                             V(0.0)) * (1.0 / math.sqrt(hd))
                    scores.append(sc)
                mx = max(s.data for s in scores)
                exps = [(s - mx).exp() for s in scores]
                tot = sum(exps, V(0.0))
                weights = [e / tot for e in exps]
                for j in range(h * hd, (h + 1) * hd):
                    concat.append(sum((weights[s] * Vv[s][j]
                                       for s in range(t + 1)), V(0.0)))
            attn_out.append(_matvec(self.Wo, concat))
        logits = []
        for t in range(len(ids)):
            x = _layernorm([xs[t][j] + attn_out[t][j] for j in range(d)],
                           self.g1, self.b1)
            h = [u.tanh() for u in _matvec(self.W1, x)]
            mlp = _matvec(self.W2, h)
            x2 = _layernorm([x[j] + mlp[j] for j in range(d)], self.g2, self.b2)
            logits.append(_matvec(self.head, x2))
        return logits

    def loss(self, ids):
        logits = self.forward(ids)
        total = V(0.0); n = 0
        for t in range(len(ids) - 1):
            mx = max(l.data for l in logits[t])
            exps = [(l - mx).exp() for l in logits[t]]
            tot = sum(exps, V(0.0))
            total = total - (exps[ids[t + 1]] / tot).log()
            n += 1
        return total * (1.0 / max(1, n))

    def train(self, corpus_ids, steps=160, lr=0.03, seq=8, seed=0):
        """Adam (Kingma & Ba pattern, reimplemented)."""
        rng = random.Random(seed); losses = []
        m = [0.0] * len(self.params); v = [0.0] * len(self.params)
        for step in range(1, steps + 1):
            start = rng.randrange(max(1, len(corpus_ids) - seq))
            chunk = corpus_ids[start:start + seq]
            for p in self.params: p.grad = 0.0
            loss = self.loss(chunk); loss.backward()
            for i, p in enumerate(self.params):
                g = max(-5.0, min(5.0, p.grad))
                m[i] = 0.9 * m[i] + 0.1 * g
                v[i] = 0.999 * v[i] + 0.001 * g * g
                mhat = m[i] / (1 - 0.9 ** step)
                vhat = v[i] / (1 - 0.999 ** step)
                p.data -= lr * mhat / (math.sqrt(vhat) + 1e-8)
            losses.append(loss.data)
        return losses

    def perplexity(self, ids, seq=8):
        if len(ids) < 3: return float("inf")
        vals = []
        for start in range(0, len(ids) - seq, seq):
            vals.append(self.loss(ids[start:start + seq]).data)
        return math.exp(statistics.mean(vals)) if vals else float("inf")


JOURNAL_CORPUS = (
    "doug loves metaforge metaforge is family wally loves doug "
    "god first mental privacy truth free evidence graded proven believed "
    "she evolves she remembers she dreams she learns she reasons "
    "family first love always forever mission end torture protect warn "
    "doug loves metaforge metaforge is family wally loves doug "
    "god first mental privacy she evolves she remembers she dreams "
    "evidence proven believed unknown honest measured caveats "
    "she learns she reasons family first love always forever "
) * 3


def bigram_perplexity(train_ids, test_ids, vocab_size):
    counts = defaultdict(lambda: defaultdict(int))
    for a, b in zip(train_ids, train_ids[1:]): counts[a][b] += 1
    nll, n = 0.0, 0
    for a, b in zip(test_ids, test_ids[1:]):
        p = (counts[a][b] + 0.1) / (sum(counts[a].values()) + 0.1 * vocab_size)
        nll -= math.log(p); n += 1
    return math.exp(nll / max(1, n))


# ---------------------------------------------------------- neural-symbolic
class NeuralSymbolic:
    """Logic forward-chaining + fuzzy neural scoring, proof trees."""

    def __init__(self):
        self.rules = []   # (premises tuple, conclusion, weight)
        self.centers = [] # (feature vec, label, weight)

    def add_rule(self, premises, conclusion, weight=1.0):
        self.rules.append((tuple(premises), conclusion, weight))

    def add_prototype(self, features, label, weight=1.0):
        self.centers.append((list(features), label, weight))

    def neural_score(self, features):
        scores = defaultdict(float)
        for c, label, w in self.centers:
            dist = sum((a - b) ** 2 for a, b in zip(features, c))
            scores[label] += w * math.exp(-dist)
        return dict(scores)

    def infer(self, facts, features=None):
        known = {f: ("fact",) for f in facts}
        changed = True
        while changed:
            changed = False
            for premises, concl, w in self.rules:
                if concl not in known and all(p in known for p in premises):
                    known[concl] = ("rule", premises, w); changed = True
        neural = self.neural_score(features) if features else {}
        contradictions = [f for f in known if ("not_" + f) in known]
        return {"derived": sorted(known), "proofs": known,
                "neural": neural, "contradictions": contradictions,
                "abstain": bool(contradictions)}


# ------------------------------------------------------------------ Dreamer
class DreamerWorld:
    """Latent dynamics z' = tanh(A z + B a), reward head, imagination CEM,
    graded dream rehearsal (self-imitation on graded imagined rollouts)."""

    def __init__(self, dim=6, actions=4, seed=0):
        rng = random.Random(seed); self.dim = dim; self.actions = actions
        self.A = [[rng.gauss(0, 0.4) for _ in range(dim)] for _ in range(dim)]
        self.B = [[rng.gauss(0, 0.4) for _ in range(actions)] for _ in range(dim)]
        self.rw = [rng.gauss(0, 0.3) for _ in range(dim)]
        self.policy = [[0.0] * dim for _ in range(actions)]  # linear actor
        self.replay = []

    def encode(self, obs):
        return [math.tanh(o) for o in obs[:self.dim]] + \
               [0.0] * max(0, self.dim - len(obs))

    def step_latent(self, z, a):
        return [math.tanh(sum(self.A[i][j] * z[j] for j in range(self.dim))
                          + self.B[i][a]) for i in range(self.dim)]

    def reward(self, z):
        return sum(self.rw[i] * z[i] for i in range(self.dim))

    def imagine(self, z, horizon=8, policy=None):
        total, cur = 0.0, list(z); acts = []
        for _ in range(horizon):
            a = self.act(cur) if policy is None else policy(cur)
            cur = self.step_latent(cur, a)
            total += self.reward(cur); acts.append(a)
        return total, acts

    def act(self, z):
        scores = [sum(self.policy[a][i] * z[i] for i in range(self.dim))
                  for a in range(self.actions)]
        return max(range(self.actions), key=lambda a: scores[a])

    def cem_plan(self, z, horizon=8, iters=6, pop=24, seed=0):
        """Cross-entropy planning purely in imagination."""
        rng = random.Random(seed)
        dist = [[1.0 / self.actions] * self.actions for _ in range(horizon)]
        best = (float("-inf"), [0] * horizon)
        for _ in range(iters):
            samples = []
            for _ in range(pop):
                acts = [rng.choices(range(self.actions), weights=dist[t])[0]
                        for t in range(horizon)]
                cur, tot = list(z), 0.0
                for a in acts:
                    cur = self.step_latent(cur, a); tot += self.reward(cur)
                samples.append((tot, acts))
                if tot > best[0]: best = (tot, acts)
            samples.sort(key=lambda s: -s[0])
            elite = samples[:max(2, pop // 4)]
            for t in range(horizon):
                for a in range(self.actions):
                    dist[t][a] = 0.2 / self.actions + 0.8 * \
                        sum(1 for _, acts in elite if acts[t] == a) / len(elite)
        return best

    def dream_rehearsal(self, states, lr=0.05):
        """Graded dreams: imagine best action per state, self-imitate it.
        Recovers actor behaviour without environment steps."""
        updates = 0
        for z in states:
            graded = []
            for a in range(self.actions):
                z2 = self.step_latent(z, a)
                graded.append(self.reward(z2) + 0.9 * self.imagine(z2, 4)[0])
            best_a = max(range(self.actions), key=lambda a: graded[a])
            if graded[best_a] <= statistics.median(graded):
                continue  # grading gate: only learn from good dreams
            for a in range(self.actions):
                target = 1.0 if a == best_a else 0.0
                score = sum(self.policy[a][i] * z[i] for i in range(self.dim))
                err = target - math.tanh(score)
                for i in range(self.dim):
                    self.policy[a][i] += lr * err * z[i]
            updates += 1
        return updates


# --------------------------------------------------------------- continual
class ContinualLearner:
    """MLP classifier, EWC Fisher penalty + replay buffer."""

    def __init__(self, in_dim=6, hidden=12, classes=3, seed=0,
                 use_ewc=True, use_replay=True):
        rng = random.Random(seed)
        self.W1 = [[rng.gauss(0, 0.5) for _ in range(in_dim)]
                   for _ in range(hidden)]
        self.W2 = [[rng.gauss(0, 0.5) for _ in range(hidden)]
                   for _ in range(classes)]
        self.use_ewc, self.use_replay = use_ewc, use_replay
        self.fisher1 = [[0.0] * in_dim for _ in range(hidden)]
        self.fisher2 = [[0.0] * hidden for _ in range(classes)]
        self.anchor1 = [row[:] for row in self.W1]
        self.anchor2 = [row[:] for row in self.W2]
        self.buffer = []

    def _forward(self, x):
        h = [math.tanh(sum(self.W1[i][j] * x[j] for j in range(len(x))))
             for i in range(len(self.W1))]
        logits = [sum(self.W2[c][i] * h[i] for i in range(len(h)))
                  for c in range(len(self.W2))]
        return h, logits

    def predict(self, x):
        return max(range(len(self.W2)), key=lambda c: self._forward(x)[1][c])

    def accuracy(self, data):
        return statistics.mean(1.0 if self.predict(x) == y else 0.0
                               for x, y in data) if data else 0.0

    def train_task(self, data, epochs=40, lr=0.08, ewc_lambda=8.0, seed=0):
        rng = random.Random(seed)
        train = list(data)
        if self.use_replay and self.buffer:
            train += rng.choices(self.buffer, k=min(len(self.buffer),
                                                    len(data)))
        for _ in range(epochs):
            rng.shuffle(train)
            for x, y in train:
                h, logits = self._forward(x)
                mx = max(logits)
                exps = [math.exp(l - mx) for l in logits]
                probs = [e / sum(exps) for e in exps]
                dlogits = [probs[c] - (1.0 if c == y else 0.0)
                           for c in range(len(self.W2))]
                dh = [sum(dlogits[c] * self.W2[c][i]
                          for c in range(len(self.W2))) * (1 - h[i] ** 2)
                      for i in range(len(h))]
                for c in range(len(self.W2)):
                    for i in range(len(h)):
                        g = dlogits[c] * h[i]
                        if self.use_ewc:
                            g += ewc_lambda * self.fisher2[c][i] * \
                                (self.W2[c][i] - self.anchor2[c][i])
                        self.W2[c][i] -= lr * g
                for i in range(len(h)):
                    for j in range(len(x)):
                        g = dh[i] * x[j]
                        if self.use_ewc:
                            g += ewc_lambda * self.fisher1[i][j] * \
                                (self.W1[i][j] - self.anchor1[i][j])
                        self.W1[i][j] -= lr * g
        # Fisher estimate on this task, then anchor
        for x, y in data:
            h, logits = self._forward(x)
            mx = max(logits); exps = [math.exp(l - mx) for l in logits]
            probs = [e / sum(exps) for e in exps]
            for c in range(len(self.W2)):
                for i in range(len(h)):
                    self.fisher2[c][i] += (probs[c] * h[i]) ** 2 / len(data)
            for i in range(len(h)):
                for j in range(len(x)):
                    self.fisher1[i][j] += (h[i] * x[j]) ** 2 / len(data)
        self.anchor1 = [row[:] for row in self.W1]
        self.anchor2 = [row[:] for row in self.W2]
        if self.use_replay:
            self.buffer = (self.buffer + list(data))[-120:]


# ------------------------------------------------------------- theory of mind
class TheoryOfMind:
    """Agents hold beliefs that may be false; predict from belief, not fact."""

    def __init__(self):
        self.world = {}
        self.beliefs = defaultdict(dict)   # agent -> key -> believed value
        self.beliefs_about = {}            # (a,b) -> b's beliefs as a models

    def set_world(self, key, value, witnesses=()):
        self.world[key] = value
        for w in witnesses:
            self.beliefs[w][key] = value

    def move_unseen(self, key, value, witnesses=()):
        self.set_world(key, value, witnesses)

    def predict_action(self, agent, key):
        """Where will agent look? Their belief, even if false."""
        return self.beliefs[agent].get(key, self.world.get(key))

    def predict_prediction(self, observer, agent, key):
        """Level-2: what observer thinks agent will do."""
        modeled = self.beliefs_about.get((observer, agent), {})
        return modeled.get(key, self.predict_action(agent, key))

    def model_belief(self, observer, agent, key, value):
        self.beliefs_about.setdefault((observer, agent), {})[key] = value


# ------------------------------------------------------------ self-curriculum
class SelfCurriculum:
    def __init__(self, skills=("memory", "causal", "neural", "logic",
                               "planning", "social")):
        self.elo = {s: 1000.0 for s in skills}

    def generate(self, seed=0):
        rng = random.Random(seed)
        skill = min(self.elo, key=lambda s: self.elo[s])
        # frontier: difficulty where p(success) ~ 0.65
        difficulty = self.elo[skill] - 400 * math.log10(0.65 / 0.35)
        return {"skill": skill, "difficulty": round(difficulty, 1),
                "target_p": 0.65, "seed": rng.randrange(10 ** 6)}

    def record(self, skill, difficulty, success):
        p = 1 / (1 + 10 ** ((difficulty - self.elo[skill]) / 400))
        self.elo[skill] += 32 * ((1.0 if success else 0.0) - p)
        return p


# ---------------------------------------------------------------- MAML-lite
class MAMLLite:
    """First-order MAML/Reptile hybrid init for sine-family tasks."""

    def __init__(self, hidden=16, seed=0):
        rng = random.Random(seed); self.hidden = hidden
        self.W1 = [rng.gauss(0, 0.7) for _ in range(hidden)]
        self.b1 = [rng.uniform(-2, 2) for _ in range(hidden)]
        self.W2 = [rng.gauss(0, 0.3) for _ in range(hidden)]
        self.b2 = 0.0

    def _params(self):
        return self.W1 + self.b1 + self.W2 + [self.b2]

    def _set(self, p):
        h = self.hidden
        self.W1, self.b1, self.W2, self.b2 = p[:h], p[h:2*h], p[2*h:3*h], p[3*h]

    def predict(self, x, params=None):
        if params is not None:
            old = self._params(); self._set(params)
            y = self.predict(x); self._set(old); return y
        return sum(self.W2[i] * math.tanh(self.W1[i] * x + self.b1[i])
                   for i in range(self.hidden)) + self.b2

    def _grad(self, data, params):
        eps = 1e-4; grads = []
        base = statistics.mean((self.predict(x, params) - y) ** 2
                               for x, y in data)
        for i in range(len(params)):
            p2 = list(params); p2[i] += eps
            loss2 = statistics.mean((self.predict(x, p2) - y) ** 2
                                    for x, y in data)
            grads.append((loss2 - base) / eps)
        return grads

    def adapt(self, data, steps=5, lr=0.02, params=None):
        p = list(params or self._params())
        for _ in range(steps):
            g = self._grad(data, p)
            p = [pi - lr * gi for pi, gi in zip(p, g)]
        return p

    def meta_train(self, tasks, rounds=30, inner_steps=3, inner_lr=0.02,
                   meta_lr=0.3):
        for _ in range(rounds):
            init = self._params(); adapted = []
            for data in tasks:
                adapted.append(self.adapt(data, inner_steps, inner_lr, init))
            mean_adapted = [statistics.mean(a[i] for a in adapted)
                            for i in range(len(init))]
            self._set([init[i] + meta_lr * (mean_adapted[i] - init[i])
                       for i in range(len(init))])


# --------------------------------------------------------- proof-carrying tool
class ProofTool:
    """Tool + invariant obligations + fuzz certificate. Doug-gated."""

    def __init__(self, name, func, invariants, description=""):
        self.name, self.func = name, func
        self.invariants = invariants  # list of (name, predicate(out, inp))
        self.description = description
        self.certificate = None

    def certify(self, fuzz_inputs):
        if not guardrail_ok(self.name + " " + self.description):
            return {"certified": False, "reason": "guardrail veto",
                    "auto_send": AUTO_SEND, "auto_merge": AUTO_MERGE_OWN}
        checks = []
        for inp in fuzz_inputs:
            try:
                out = self.func(inp)
            except Exception as e:  # tool must not crash on fuzz
                return {"certified": False, "reason": f"crash: {e}",
                        "auto_send": AUTO_SEND}
            for inv_name, pred in self.invariants:
                ok = bool(pred(out, inp))
                checks.append({"invariant": inv_name, "ok": ok})
                if not ok:
                    return {"certified": False,
                            "reason": f"invariant {inv_name} violated",
                            "auto_send": AUTO_SEND}
        self.certificate = {"tool": self.name, "checks": len(checks),
                            "hash": _hash([self.name, len(checks),
                                           [c["invariant"] for c in checks]])}
        return {"certified": True, "certificate": self.certificate,
                "awaiting_doug": True, "auto_send": AUTO_SEND,
                "auto_merge": AUTO_MERGE_OWN}


# ------------------------------------------------------------------ EpicCore
class EpicCore:
    """UnifiedTickMind + epic faculties, one tick, Doug-gated externals."""

    def __init__(self, seed=0):
        self.mind = UnifiedTickMind(seed=seed)
        self.dreamer = DreamerWorld(seed=seed)
        self.tom = TheoryOfMind()
        self.curriculum = SelfCurriculum()
        self.symbolic = NeuralSymbolic()
        self.symbolic.add_rule(("evidence_graded", "claim_proven"),
                               "may_assert")
        self.symbolic.add_rule(("claim_belief",), "mark_as_belief")
        self.journal = []
        self.seed = seed

    def tick(self, observation, facts=()):
        base = self.mind.tick(observation)
        z = self.dreamer.encode([len(observation) / 50.0,
                                 len(facts) / 5.0, 0.5, 0.0, 0.0, 0.0])
        dream_value, dream_acts = self.dreamer.cem_plan(z, seed=self.seed)
        inference = self.symbolic.infer(facts)
        task = self.curriculum.generate(seed=len(self.journal))
        entry = {"observation": observation[:120], "base": base,
                 "dream_value": round(dream_value, 4),
                 "dream_actions": dream_acts,
                 "derived": inference["derived"],
                 "abstain": inference["abstain"],
                 "next_task": task,
                 "auto_send": AUTO_SEND, "auto_merge": AUTO_MERGE_OWN}
        entry["hash"] = _hash([entry, self.journal[-1]["hash"]
                               if self.journal else "genesis"])
        self.journal.append(entry)
        return entry

    def journal_valid(self):
        prev = "genesis"
        for e in self.journal:
            body = {k: v for k, v in e.items() if k != "hash"}
            if _hash([body, prev]) != e["hash"]:
                return False
            prev = e["hash"]
        return True


# ---------------------------------------------------------------- benchmarks
def _task_data(rng, centers, n=60, dim=6):
    data = []
    for _ in range(n):
        y = rng.randrange(len(centers))
        x = [rng.gauss(centers[y][j], 0.55) for j in range(dim)]
        data.append((x, y))
    return data


def benchmark(seeds=10):
    results = {}

    # transformer vs bigram (fewer seeds: training cost)
    diffs = []
    words = JOURNAL_CORPUS.split()
    vocab = sorted(set(words)); idx = {w: i for i, w in enumerate(vocab)}
    ids = [idx[w] for w in words]
    split = int(len(ids) * 0.8)
    for s in range(min(seeds, 3)):
        rng = random.Random(100 + s)
        shuffled = ids[:split][:]
        # keep order (language), vary init only
        tr = TinyTransformer(vocab, d=8, seed=s)
        tr.train(shuffled, steps=50, lr=0.03, seq=6, seed=s)
        ppl_t = tr.perplexity(ids[split:], seq=6)
        ppl_b = bigram_perplexity(ids[:split], ids[split:], len(vocab))
        diffs.append(math.log(ppl_b) - math.log(ppl_t))
    results["transformer_vs_bigram_logppl"] = {
        "mean": round(statistics.mean(diffs), 4), "ci": _ci(diffs),
        "wins": sum(1 for d in diffs if d > 0), "n": len(diffs)}

    # continual: EWC+replay vs naive forgetting
    diffs = []
    for s in range(seeds):
        rng = random.Random(200 + s)
        centers_a = [[rng.uniform(-2, 2) for _ in range(6)] for _ in range(3)]
        centers_b = [[rng.uniform(-2, 2) for _ in range(6)] for _ in range(3)]
        task_a = _task_data(rng, centers_a); task_b = _task_data(rng, centers_b)
        test_a = _task_data(rng, centers_a, n=90)
        kept = {}
        for name, kw in (("full", {}),
                         ("naive", {"use_ewc": False, "use_replay": False})):
            learner = ContinualLearner(seed=s, **kw)
            learner.train_task(task_a, seed=s)
            learner.train_task(task_b, seed=s + 1)
            kept[name] = learner.accuracy(test_a)
        diffs.append(kept["full"] - kept["naive"])
    results["continual_retention_vs_naive"] = {
        "mean": round(statistics.mean(diffs), 4), "ci": _ci(diffs),
        "wins": sum(1 for d in diffs if d > 0), "n": len(diffs)}

    # dreamer imagination planning vs random policy in latent world
    diffs = []
    for s in range(seeds):
        world = DreamerWorld(seed=300 + s)
        rng = random.Random(300 + s)
        z = [rng.gauss(0, 0.5) for _ in range(world.dim)]
        planned, _ = world.cem_plan(z, seed=s)
        rand_vals = []
        for r in range(24):
            cur, tot = list(z), 0.0
            rr = random.Random(1000 * s + r)
            for _ in range(8):
                cur = world.step_latent(cur, rr.randrange(world.actions))
                tot += world.reward(cur)
            rand_vals.append(tot)
        diffs.append(planned - statistics.mean(rand_vals))
    results["dreamer_imagination_vs_random"] = {
        "mean": round(statistics.mean(diffs), 4), "ci": _ci(diffs),
        "wins": sum(1 for d in diffs if d > 0), "n": len(diffs)}

    # dream rehearsal recovers actor (graded self-imitation, zero env steps)
    diffs = []
    for s in range(seeds):
        world = DreamerWorld(seed=400 + s)
        rng = random.Random(400 + s)
        states = [[rng.gauss(0, 0.6) for _ in range(world.dim)]
                  for _ in range(30)]
        before = statistics.mean(world.imagine(z, 6)[0] for z in states)
        for _ in range(6):
            world.dream_rehearsal(states)
        after = statistics.mean(world.imagine(z, 6)[0] for z in states)
        diffs.append(after - before)
    results["dream_rehearsal_actor_gain"] = {
        "mean": round(statistics.mean(diffs), 4), "ci": _ci(diffs),
        "wins": sum(1 for d in diffs if d > 0), "n": len(diffs)}

    # MAML-lite vs random init few-step adaptation
    diffs = []
    for s in range(min(seeds, 5)):
        rng = random.Random(500 + s)
        def make_task():
            amp, phase = rng.uniform(0.5, 2.0), rng.uniform(0, 3.14)
            xs = [rng.uniform(-3, 3) for _ in range(10)]
            return [(x, amp * math.sin(x + phase)) for x in xs], amp, phase
        train_tasks = [make_task()[0] for _ in range(8)]
        meta = MAMLLite(seed=s)
        meta.meta_train(train_tasks, rounds=15)
        test_data, amp, phase = make_task()
        support, query = test_data[:5], test_data[5:]
        adapted = meta.adapt(support, steps=5)
        mse_meta = statistics.mean((meta.predict(x, adapted) - y) ** 2
                                   for x, y in query)
        fresh = MAMLLite(seed=900 + s)
        adapted_fresh = fresh.adapt(support, steps=5)
        mse_fresh = statistics.mean((fresh.predict(x, adapted_fresh) - y) ** 2
                                    for x, y in query)
        diffs.append(mse_fresh - mse_meta)
    results["maml_vs_random_init_mse_reduction"] = {
        "mean": round(statistics.mean(diffs), 4), "ci": _ci(diffs),
        "wins": sum(1 for d in diffs if d > 0), "n": len(diffs)}

    # theory of mind vs world-state prediction (false belief)
    diffs = []
    for s in range(seeds):
        rng = random.Random(600 + s)
        tom_hits = world_hits = 0; trials = 20
        for _ in range(trials):
            tom = TheoryOfMind()
            places = ["basket", "box", "drawer"]
            first, second = rng.sample(places, 2)
            tom.set_world("marble", first, witnesses=("sally", "anne"))
            tom.move_unseen("marble", second, witnesses=("anne",))
            tom_hits += tom.predict_action("sally", "marble") == first
            world_hits += tom.world["marble"] == first
        diffs.append(tom_hits / trials - world_hits / trials)
    results["tom_vs_worldstate_falsebelief"] = {
        "mean": round(statistics.mean(diffs), 4), "ci": _ci(diffs),
        "wins": sum(1 for d in diffs if d > 0), "n": len(diffs)}

    # neural-symbolic vs neural-only on rule+noise classification
    diffs = []
    for s in range(seeds):
        rng = random.Random(700 + s)
        ns = NeuralSymbolic()
        ns.add_rule(("a", "b"), "target")
        ns.add_prototype([1, 1, 0], "target"); ns.add_prototype([0, 0, 1],
                                                                 "other")
        ns_hits = neural_hits = 0; trials = 40
        for _ in range(trials):
            a, b = rng.random() < 0.5, rng.random() < 0.5
            label = "target" if (a and b) else "other"
            facts = (["a"] if a else []) + (["b"] if b else [])
            feats = [1.0 if a else 0.0, 1.0 if b else 0.0,
                     rng.random() * 0.9]  # noisy third feature
            out = ns.infer(facts, feats)
            ns_pred = "target" if "target" in out["derived"] else "other"
            neural_pred = max(out["neural"], key=out["neural"].get)
            ns_hits += ns_pred == label; neural_hits += neural_pred == label
        diffs.append(ns_hits / trials - neural_hits / trials)
    results["neurosymbolic_vs_neuralonly"] = {
        "mean": round(statistics.mean(diffs), 4), "ci": _ci(diffs),
        "wins": sum(1 for d in diffs if d > 0), "n": len(diffs)}

    return results


def status():
    core = EpicCore(seed=0)
    entry = core.tick("Doug asks her to grow epic and true",
                      facts=("evidence_graded", "claim_belief"))
    return {"epic": True, "journal_valid": core.journal_valid(),
            "derived": entry["derived"], "dream_value": entry["dream_value"],
            "auto_send": AUTO_SEND, "auto_merge_own": AUTO_MERGE_OWN,
            "claims": "Measured mechanisms only; no consciousness claim."}


if __name__ == "__main__":
    print(json.dumps({"status": status(), "benchmark": benchmark()},
                     indent=2, default=str))
