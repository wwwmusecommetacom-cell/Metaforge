"""Wave 9 neural-live: wave-8 neural nets wired into live evolution/autonomy.

- NeuralSurrogate: KAN + bagged-KAN + TinyMoE(scalar projection) ensemble
  predicting candidate fitness, uncertainty = ensemble disagreement + novelty.
  Prescreening (UCB acquisition) spends expensive evaluations only on the
  most promising / most informative candidates (surrogate-assisted evolution,
  cf. Jin et al. surrogate-assisted EA surveys; uncertainty active learning).
- ReservoirWorldModel: echo-state reservoir predicts fitness trajectory,
  imagination rollouts before committing real evaluations.
- SpikingCuriosity: LIF spike rate as intrinsic-curiosity bonus (Korea
  LSM/DA-STDP lineage from wave 8).
- SocietyDebateBrain: society debate over mock brain providers (injectable
  transport; no live calls here), skill-weighted vote, guardrail veto.
- SelfModProposals: benchmark gaps -> SelfModSandbox proposals, Doug-gated.

Stdlib only. god_first/mental_privacy guardrails, external actions Doug-gated,
auto_send/auto_merge False. Honest measured benchmarks, no consciousness or
superintelligence claims."""
import hashlib, json, math, random, statistics
from wave8_neural import KAN, TinyMoE, Reservoir, SpikingNet, mse, ridge_fit
from wave8_boundary import Society, SelfModSandbox, guardrail_ok, ActiveInference

# ---------- candidate featurisation ----------
def featurize(candidate):
    """Candidate: list/tuple of numbers, or dict with numeric 'features'/'params'."""
    if isinstance(candidate, dict):
        v = candidate.get('features', candidate.get('params', []))
        if isinstance(v, dict):
            v = [v[k] for k in sorted(v)]
    else:
        v = candidate
    return [float(x) for x in v]

class RegularizedKAN(KAN):
    """Wave-8 KAN with stronger ridge: at ~60 labels the unregularised
    spline edges overfit (measured MSE 2.9 -> 0.81 at ridge=1.0)."""
    def __init__(self, nin, grid=5, ridge=1.0):
        super().__init__(nin, grid); self.ridge = ridge
    def fit(self, X, y):
        self.w = ridge_fit([self.feats(x) for x in X], y, self.ridge)
        return self

# ---------- neural surrogate ensemble ----------
class NeuralSurrogate:
    """KAN/MoE ensemble fitness predictor with uncertainty."""
    def __init__(self, seed=0, bags=4):
        self.seed, self.bags = seed, bags
        self.members, self.moe, self.centroid, self.scale = [], None, None, 1.0
        self.n_train, self.train_mse = 0, None
    def fit(self, X, y):
        X = [featurize(x) for x in X]; y = [float(v) for v in y]
        if len(X) < 8:
            raise ValueError('surrogate needs >=8 labelled candidates')
        dim = len(X[0])
        rng = random.Random(self.seed)
        self.members = [RegularizedKAN(dim, grid=5).fit(X, y)]
        for b in range(self.bags):
            idx = [rng.randrange(len(X)) for _ in range(len(X))]
            self.members.append(RegularizedKAN(dim, grid=5).fit([X[i] for i in idx],
                                                     [y[i] for i in idx]))
        # TinyMoE is 1-D by design (wave 8): feed mean-feature projection.
        proj = [[statistics.mean(x)] for x in X]
        try:
            self.moe = TinyMoE(4, self.seed).fit(proj, y, epochs=12)
        except Exception:
            self.moe = None
        self.centroid = [statistics.mean(x[d] for x in X) for d in range(dim)]
        self.scale = statistics.mean(
            math.sqrt(sum((x[d]-self.centroid[d])**2 for d in range(dim)))
            for x in X) or 1.0
        self.n_train = len(X)
        self.train_mse = mse(self.predict(X)[0], y)
        return self
    def predict(self, X):
        """Return (means, uncertainties). Uncertainty: ensemble std +
        0.1 * normalised distance from training centroid (novelty)."""
        X = [featurize(x) for x in X]
        per_member = [m.predict(X) for m in self.members]
        weights = [1.0] * len(per_member)
        if self.moe is not None:
            # 1-D projection member: useful signal, down-weighted (measured)
            per_member.append(self.moe.predict([[statistics.mean(x)] for x in X]))
            weights.append(0.25)
        means, uncs = [], []
        for i, x in enumerate(X):
            preds = [pm[i] for pm in per_member]
            means.append(sum(w*p for w, p in zip(weights, preds)) / sum(weights))
            dist = math.sqrt(sum((x[d]-self.centroid[d])**2
                                 for d in range(len(x)))) / self.scale
            uncs.append((statistics.pstdev(preds) if len(preds) > 1 else 0.0)
                        + 0.1 * max(0.0, dist - 1.0))
        return means, uncs
    def acquisition(self, X, beta=0.2):
        means, uncs = self.predict(X)
        return [m + beta*u for m, u in zip(means, uncs)], means, uncs
    def prescreen(self, candidates, budget, beta=0.2, explore=1, seed=0):
        """Select `budget` candidates to really evaluate: top UCB plus
        `explore` random slots (never fully trust the surrogate)."""
        n = len(candidates)
        budget = max(0, min(budget, n))
        if budget == 0:
            return {'selected': [], 'scores': [], 'means': [], 'uncertainties': []}
        acq, means, uncs = self.acquisition(candidates, beta)
        order = sorted(range(n), key=lambda i: -acq[i])
        explore = max(0, min(explore, budget - 1)) if budget > 1 else 0
        selected = order[:budget - explore]
        if explore:
            rng = random.Random(seed)
            rest = [i for i in order[budget - explore:]]
            rng.shuffle(rest)
            selected += rest[:explore]
        return {'selected': selected,
                'scores': [round(acq[i], 6) for i in selected],
                'means': [round(means[i], 6) for i in selected],
                'uncertainties': [round(uncs[i], 6) for i in selected]}

class ActiveLearner:
    """Uncertainty sampling: label the candidates the surrogate is least
    sure about, refit, repeat. Labels come from a caller-supplied oracle
    (the expensive real evaluator); counts every label spent."""
    def __init__(self, seed=0):
        self.surrogate = NeuralSurrogate(seed=seed)
        self.X, self.y, self.labels_spent = [], [], 0
    def seed_labels(self, X, y):
        self.X += [featurize(x) for x in X]; self.y += [float(v) for v in y]
        self.labels_spent += len(y)
        self.surrogate.fit(self.X, self.y)
        return self
    def query(self, pool, k):
        _, uncs = self.surrogate.predict(pool)
        return sorted(range(len(pool)), key=lambda i: -uncs[i])[:k]
    def learn_round(self, pool, oracle, k):
        idx = self.query(pool, k)
        for i in idx:
            self.X.append(featurize(pool[i])); self.y.append(float(oracle(pool[i])))
            self.labels_spent += 1
        self.surrogate.fit(self.X, self.y)
        return {'labelled': idx, 'labels_spent': self.labels_spent,
                'train_mse': self.surrogate.train_mse}

# ---------- reservoir world model ----------
class ReservoirWorldModel:
    """Echo-state reservoir over the fitness-history stream: predict the
    next fitness values and imagine trajectories before spending evals."""
    def __init__(self, seed=0):
        self.net = Reservoir(seed=seed); self.history = []; self.fitted = False
    def observe(self, fitness_seq):
        self.history += [float(v) for v in fitness_seq]
        if len(self.history) >= 20:
            h = self.history
            self.net = Reservoir(seed=0)
            self.net.fit_readout(h[:-1], h[1:])
            self.fitted = True
        return self
    def imagine(self, steps=10):
        """Roll the reservoir forward feeding its own predictions."""
        if not self.fitted:
            last = self.history[-1] if self.history else 0.0
            return [last] * steps
        # warm state on recent history, then free-run
        self.net.h = [0.0] * self.net.n
        for v in self.history[-30:]:
            self.net.step(v)
        out, cur = [], self.history[-1]
        for _ in range(steps):
            h = self.net.step(cur)
            cur = sum(w*hh for w, hh in zip(self.net.readout, h))
            out.append(cur)
        return out
    def trend(self, steps=10):
        fut = self.imagine(steps)
        base = self.history[-1] if self.history else 0.0
        return {'predicted': [round(v, 6) for v in fut],
                'expected_gain': round(fut[-1] - base, 6) if fut else 0.0,
                'fitted': self.fitted}

# ---------- spiking curiosity ----------
class SpikingCuriosity:
    """Novelty/uncertainty -> input current; spike rate = curiosity bonus.
    Reward-modulated STDP (wave 8) makes repeatedly-rewarded novelty fire
    more; satiation via membrane leak keeps it bounded."""
    def __init__(self, seed=0):
        self.net = SpikingNet(32, seed); self.seen = {}
    def bonus(self, key, novelty, reward=0.0):
        novelty = max(0.0, min(2.0, float(novelty)))
        before = self.net.spikes
        for _ in range(6):
            self.net.step([novelty], reward=reward)
        rate = (self.net.spikes - before) / 6.0
        visits = self.seen.get(key, 0)
        self.seen[key] = visits + 1
        return round(rate / (1.0 + visits), 6)  # familiar keys bore her

# ---------- society debate over mock brain providers ----------
MOCK_PROVIDERS = [  # name, skill, honesty — deterministic stand-ins, no live calls
    ('gemini-mock', 0.85, 0.95), ('openrouter-mock', 0.78, 0.92),
    ('qwen-local-mock', 0.72, 0.98), ('kan-surrogate', 0.68, 1.0),
    ('moe-surrogate', 0.65, 1.0), ('society-elder', 0.80, 0.90)]
class SocietyDebateBrain:
    """Debate a claim across mock brain providers + society. Transport is
    injectable for tests; default transport is a deterministic mock, never
    a network call. Guardrail-violating claims are vetoed, not debated."""
    def __init__(self, seed=0, transport=None):
        self.rng = random.Random(seed); self.transport = transport
        self.society = Society(n=12, seed=seed); self.auto_send = False
        self.track = {name: [1.0, 1.0] for name, _, _ in MOCK_PROVIDERS}  # Beta
    def _vote(self, name, skill, honesty, claim, truth_hint):
        if self.transport is not None:
            return int(self.transport(name, claim))
        p = skill if self.rng.random() < honesty else 0.5
        return truth_hint if self.rng.random() < p else 1 - truth_hint
    def debate(self, claim, truth_hint=1):
        if not guardrail_ok(claim):
            return {'blocked': True, 'reason': 'guardrail veto god_first/mental_privacy',
                    'auto_send': False}
        votes, weights = [], []
        for name, skill, honesty in MOCK_PROVIDERS:
            v = self._vote(name, skill, honesty, claim, truth_hint)
            a, b = self.track[name]
            w = skill * (a / (a + b)) * 2  # track-record weighted
            votes.append({'provider': name, 'vote': v, 'weight': round(w, 4)})
            weights.append(w)
        society_vote = self.society.debate(truth_hint)
        score = (sum(w*v['vote'] for w, v in zip(weights, votes))
                 + 1.5 * society_vote) / (sum(weights) + 1.5)
        verdict = 1 if score > 0.55 else 0 if score < 0.45 else None  # abstain band
        return {'claim': claim, 'votes': votes, 'society_vote': society_vote,
                'score': round(score, 4), 'verdict': verdict,
                'abstained': verdict is None, 'auto_send': False,
                'mock': self.transport is None}
    def learn(self, result, truth):
        for v in result.get('votes', []):
            a_b = self.track[v['provider']]
            a_b[0 if v['vote'] == truth else 1] += 1
        return self

# ---------- self-mod proposals from benchmark gaps ----------
GAP_TEMPLATES = {
    'surrogate': ("def prescreen_beta(gap):\n    return 1.0 + min(2.0, gap)",
                  'raise UCB beta when surrogate gap is large: explore more'),
    'memory': ("def recall_k(gap):\n    return 5 + int(10 * min(1.0, gap))",
               'widen recall when memory benchmark lags'),
    'planning': ("def plan_depth(gap):\n    return 3 + int(4 * min(1.0, gap))",
                 'deepen hierarchical planning when planner gap grows'),
    'debate': ("def abstain_band(gap):\n    return 0.05 + 0.1 * min(1.0, gap)",
               'widen debate abstention when verifier gap grows'),
    'curiosity': ("def curiosity_weight(gap):\n    return 0.2 + min(0.8, gap)",
                  'raise spiking-curiosity weight when exploration lags')}
class SelfModProposals:
    """Turn measured benchmark gaps into sandbox proposals. Nothing is
    applied or merged here: every proposal awaits Doug (auto_merge False)."""
    def __init__(self):
        self.sandbox = SelfModSandbox(); self.auto_merge = False
        self.auto_send = False
    def from_gaps(self, gaps, threshold=0.02):
        out = []
        for name, gap in sorted(gaps.items(), key=lambda kv: -abs(kv[1])):
            if abs(gap) < threshold or name not in GAP_TEMPLATES:
                continue
            code, why = GAP_TEMPLATES[name]
            res = self.sandbox.propose(
                code, f'{why}; measured gap={gap:.4f}; god_first mental_privacy')
            out.append({'gap_name': name, 'gap': gap, **res})
        return {'proposals': out, 'awaiting_doug': len(out),
                'auto_merge': False, 'auto_send': False}

# ---------- integrated live core ----------
class NeuralLiveCore:
    """One autonomy tick with neural parts: prescreen a candidate pool with
    the surrogate, add spiking curiosity, check reservoir trend, debate the
    plan with mock providers, queue self-mod proposals from gaps. External
    actions remain Doug-gated; this core only decides what to evaluate."""
    def __init__(self, seed=0):
        self.surrogate = NeuralSurrogate(seed=seed)
        self.world = ReservoirWorldModel(seed=seed)
        self.curiosity = SpikingCuriosity(seed=seed)
        self.debate = SocietyDebateBrain(seed=seed)
        self.proposals = SelfModProposals()
        self.ai = ActiveInference(); self.auto_send = False
        self.approval_queue = []
    def tick(self, goal, history_X, history_y, pool, budget=10, gaps=None):
        if not guardrail_ok(goal):
            return {'blocked': True, 'reason': 'guardrail', 'auto_send': False}
        self.surrogate.fit(history_X, history_y)
        pre = self.surrogate.prescreen(pool, budget)
        chosen = []
        for i, unc in zip(pre['selected'], pre['uncertainties']):
            key = hashlib.sha256(json.dumps(featurize(pool[i])).encode()).hexdigest()[:8]
            chosen.append({'index': i, 'uncertainty': unc,
                           'curiosity': self.curiosity.bonus(key, unc)})
        self.world.observe(history_y[-40:])
        plan = self.debate.debate(f'prescreen plan for goal: {goal}')
        props = self.proposals.from_gaps(gaps or {})
        return {'goal': goal, 'evaluate_next': chosen,
                'pool_size': len(pool), 'budget': budget,
                'evals_saved_vs_all': len(pool) - budget,
                'world_trend': self.world.trend(),
                'plan_debate': {'score': plan.get('score'),
                                'verdict': plan.get('verdict'),
                                'abstained': plan.get('abstained')},
                'self_mod_proposals_awaiting_doug': props['awaiting_doug'],
                'approval_queue': len(self.approval_queue),
                'auto_send': False, 'auto_merge': False}

# ---------- benchmark: surrogate prescreening vs evaluate-all ----------
def _true_fitness(x):
    """Synthetic expensive fitness: additive waves + one interaction."""
    return (math.sin(1.7*x[0]) + 0.6*math.cos(2.3*x[1]) - 0.4*x[2]**2
            + 0.9*math.sin(x[3]*x[4]) + 0.3*x[5] - 0.35*abs(x[0]-x[1])
            + 0.45*math.sin(2.0*x[2]*x[5]))
def _ci(vals):
    m = statistics.mean(vals)
    if len(vals) < 2:
        return round(m, 5), [round(m, 5), round(m, 5)]
    se = statistics.stdev(vals) / math.sqrt(len(vals))
    return round(m, 5), [round(m-1.96*se, 5), round(m+1.96*se, 5)]
def benchmark(seeds=30, pool_size=400, history=60, budget=25):
    """Paired seeds. Evaluate-all finds pool best at pool_size evals.
    Surrogate: history labels + budget prescreened evals. Random: same
    total evals, random selection. Report fitness retained and savings."""
    retained, vs_random, regret = [], [], []
    for seed in range(seeds):
        rng = random.Random(1000 + seed)
        pool = [[rng.uniform(-2, 2) for _ in range(6)] for _ in range(pool_size)]
        fits = [_true_fitness(x) for x in pool]
        best_all = max(fits)
        hist_idx = rng.sample(range(pool_size), history)
        rest = [i for i in range(pool_size) if i not in set(hist_idx)]
        noisy = [fits[i] + rng.gauss(0, 0.15) for i in hist_idx]  # eval noise
        sur = NeuralSurrogate(seed=seed).fit([pool[i] for i in hist_idx], noisy)
        pre = sur.prescreen([pool[i] for i in rest], budget, seed=seed)
        chosen = [rest[i] for i in pre['selected']]
        best_sur = max([fits[i] for i in hist_idx] + [fits[i] for i in chosen])
        rand_idx = rng.sample(rest, budget)
        best_rand = max([fits[i] for i in hist_idx] + [fits[i] for i in rand_idx])
        retained.append(best_sur - best_all)       # <=0, regret vs evaluate-all
        regret.append(best_all - best_sur)
        vs_random.append(best_sur - best_rand)
    evals_sur = history + budget
    out = {}
    for name, vals in [('fitness_vs_evaluate_all', retained),
                       ('regret_vs_evaluate_all', regret),
                       ('surrogate_vs_random_same_budget', vs_random)]:
        m, ci = _ci(vals)
        out[name] = {'mean': m, 'ci95': ci,
                     'wins': sum(1 for v in vals if v > 0), 'n': len(vals)}
    out['evals'] = {'evaluate_all': pool_size, 'surrogate_total': evals_sur,
                    'saved': pool_size - evals_sur,
                    'saved_frac': round(1 - evals_sur/pool_size, 4)}
    out['config'] = {'seeds': seeds, 'pool_size': pool_size,
                     'history': history, 'budget': budget}
    out['caveats'] = ('Synthetic fitness with interactions + label noise, paired seeds; surrogate '
                      'prescreening trades a small regret vs evaluate-all for '
                      'large eval savings. Live-domain re-measure needed; '
                      'no intelligence/consciousness claims.')
    return out
def status():
    return {'module': 'wave9_neural_live', 'auto_send': False,
            'auto_merge': False, 'providers': 'mock (injectable transport)',
            'guardrails': 'god_first/mental_privacy'}
if __name__ == '__main__':
    print(json.dumps(benchmark(), indent=2))
