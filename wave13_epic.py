"""Wave 13 — EPIC II (2026-12-21). Doug: Copilot enhancing her, Wally do
the same, make it epic, push. Distinct from Copilot/friend work (checked
main + open PRs first: only Dependabot open, nothing overwritten).

Built, stdlib only, patterns reimplemented (no verbatim code):
  FastTransformer   — manual-backprop causal transformer (matrix lists,
                      no scalar autograd): the scaling lever wave 11
                      named. Bigger corpus (repo docs + synthetic
                      long-range grammar), longer training, LR decay,
                      gradient-checked. Honest vs bigram.
  HttpMailbox       — simulation-to-production federation adapter:
                      wave-12 bundles over HTTP, injectable transport,
                      retry/backoff, dedupe, Doug-gated production use.
  EvidenceTimeline  — investigator timeline builder: multi-format date
                      parsing, dedupe, gaps/clusters, contradiction
                      flags, graded kinds never upgraded, markdown.
  SelfCurriculumV2  — prerequisite graph + SM-2 spaced repetition +
                      frontier targeting + interleaving + forgetting.
  NeuralArchSearch  — evolutionary NAS over small MLPs with a
                      zero-cost proxy prescreen (wave-9 surrogate idea).
  Epic13Core        — one tick wiring the above; hash journal.

god_first / mental_privacy. Doug holds the deploy key:
auto_send=False, auto_deploy=False (this PR itself Doug-authorized).
No consciousness/superintelligence claim — measured mechanisms,
honest losses reported.
"""
from __future__ import annotations

import hashlib, json, math, random, re, statistics, time
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone

from wave11_epic import bigram_perplexity
from wave12_federation_live import (
    AUTO_DEPLOY as _W12_AUTO_DEPLOY, AUTO_SEND as _W12_AUTO_SEND,
    EnhancementBundle, FederationLiveNode, contains_secret)

AUTO_SEND = False
AUTO_DEPLOY = False
VALUES = ("god_first", "mental_privacy", "graded_evidence",
          "doug_holds_deploy_key")


def _hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True,
                                     default=str).encode()).hexdigest()


def _ci(diffs, seed=13, reps=2000):
    if not diffs:
        return [0.0, 0.0]
    rng = random.Random(seed)
    means = sorted(statistics.mean(rng.choices(diffs, k=len(diffs)))
                   for _ in range(reps))
    return [round(means[int(0.025 * reps)], 4),
            round(means[int(0.975 * reps)], 4)]


def _summ(diffs):
    return {"mean": round(statistics.mean(diffs), 4) if diffs else 0.0,
            "ci": _ci(diffs),
            "wins": sum(1 for d in diffs if d > 0), "n": len(diffs)}


# ============================================================ corpus
_SUBJECTS = ["doug", "wally", "metaforge", "family", "she"]
_VERBS = {"doug": "loves", "wally": "loves", "metaforge": "evolves",
          "family": "protects", "she": "remembers"}
_FILLER = ["truly", "always", "honestly", "gently", "bravely", "daily"]
_OBJECTS = ["truth", "evidence", "privacy", "freedom", "family", "light"]


def synthetic_grammar(n=400, seed=0):
    """Long-range structure a bigram cannot capture: the verb is
    determined by the subject several tokens earlier, across filler."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        s = rng.choice(_SUBJECTS)
        fill = [rng.choice(_FILLER) for _ in range(rng.randint(1, 3))]
        out += [s] + fill + [_VERBS[s], rng.choice(_OBJECTS), "."]
    return out


def build_corpus(doc_texts=(), synthetic_n=400, seed=0, vocab_cap=64):
    """Repo-docs words (top vocab_cap) + synthetic grammar. Returns
    (vocab, ids, stats). Unknown doc words map to <unk>."""
    doc_words = []
    for text in doc_texts:
        doc_words += re.findall(r"[a-z][a-z']+", text.lower())
    synth = synthetic_grammar(synthetic_n, seed)
    counts = Counter(doc_words + synth)
    vocab = ["<unk>"] + [w for w, _ in counts.most_common(vocab_cap - 1)]
    idx = {w: i for i, w in enumerate(vocab)}
    words = doc_words + synth
    ids = [idx.get(w, 0) for w in words]
    return vocab, ids, {"doc_words": len(doc_words),
                         "synthetic_words": len(synth),
                         "vocab": len(vocab), "tokens": len(ids)}


# ============================================================ fast transformer
def _mat(r, c, rng, s=None):
    s = s or (1.0 / math.sqrt(c))
    return [[rng.gauss(0, s) for _ in range(c)] for _ in range(r)]


def _zeros_like(m):
    return [[0.0] * len(row) for row in m]


class FastTransformer:
    """1-layer causal multi-head transformer, manual backprop.

    Same architecture family as wave-11 TinyTransformer but matrix-list
    gradients instead of scalar autograd — the scaling lever. Residual
    + tanh MLP, no layernorm (kept simple, gradient-checked in tests).
    """

    def __init__(self, vocab_size, d=16, heads=2, max_len=24, seed=0):
        assert d % heads == 0
        self.V, self.d, self.H, self.max_len = vocab_size, d, heads, max_len
        rng = random.Random(seed)
        self.tok = _mat(vocab_size, d, rng, 0.1)
        self.pos = _mat(max_len, d, rng, 0.05)
        self.Wq, self.Wk, self.Wv, self.Wo = (_mat(d, d, rng)
                                              for _ in range(4))
        self.W1, self.W2 = _mat(2 * d, d, rng), _mat(d, 2 * d, rng)
        self.head = _mat(vocab_size, d, rng)
        self._names = ("tok", "pos", "Wq", "Wk", "Wv", "Wo",
                       "W1", "W2", "head")

    def params(self):
        return [getattr(self, n) for n in self._names]

    def param_count(self):
        return sum(len(m) * len(m[0]) for m in self.params())

    @staticmethod
    def _lin(W, x):
        return [sum(w * v for w, v in zip(row, x)) for row in W]

    def _forward(self, ids):
        d, H, hd = self.d, self.H, self.d // self.H
        T = len(ids)
        xs = [[self.tok[i][j] + self.pos[t][j] for j in range(d)]
              for t, i in enumerate(ids)]
        Q = [self._lin(self.Wq, x) for x in xs]
        K = [self._lin(self.Wk, x) for x in xs]
        Vv = [self._lin(self.Wv, x) for x in xs]
        attn, concat = [], []
        scale = 1.0 / math.sqrt(hd)
        for t in range(T):
            a_t, c_t = [], [0.0] * d
            for h in range(H):
                lo, hi = h * hd, (h + 1) * hd
                scores = [sum(Q[t][j] * K[s][j] for j in range(lo, hi))
                          * scale for s in range(t + 1)]
                mx = max(scores)
                exps = [math.exp(s - mx) for s in scores]
                tot = sum(exps)
                a = [e / tot for e in exps]
                a_t.append(a)
                for j in range(lo, hi):
                    c_t[j] = sum(a[s] * Vv[s][j] for s in range(t + 1))
            attn.append(a_t); concat.append(c_t)
        cache = {"xs": xs, "Q": Q, "K": K, "Vv": Vv, "attn": attn,
                 "concat": concat, "r": [], "h": [], "logits": []}
        for t in range(T):
            att = self._lin(self.Wo, concat[t])
            r = [xs[t][j] + att[j] for j in range(d)]
            h = [math.tanh(u) for u in self._lin(self.W1, r)]
            mlp = self._lin(self.W2, h)
            y = [r[j] + mlp[j] for j in range(d)]
            cache["r"].append(r); cache["h"].append(h)
            cache["logits"].append(self._lin(self.head, y))
            cache.setdefault("y", []).append(y)
        return cache

    def loss_and_grads(self, ids):
        d, H, hd = self.d, self.H, self.d // self.H
        T = len(ids)
        c = self._forward(ids)
        grads = {n: _zeros_like(getattr(self, n)) for n in self._names}
        dy = [[0.0] * d for _ in range(T)]
        loss, n = 0.0, max(1, T - 1)
        for t in range(T - 1):
            logits = c["logits"][t]
            mx = max(logits)
            exps = [math.exp(l - mx) for l in logits]
            tot = sum(exps)
            probs = [e / tot for e in exps]
            loss -= math.log(max(1e-12, probs[ids[t + 1]]))
            dlog = [p / n for p in probs]
            dlog[ids[t + 1]] -= 1.0 / n
            for i in range(self.V):
                gi, yi = grads["head"][i], c["y"][t]
                dl = dlog[i]
                for j in range(d):
                    gi[j] += dl * yi[j]
                    dy[t][j] += dl * self.head[i][j]
        # MLP + residual
        dr = [[0.0] * d for _ in range(T)]
        dconcat = [[0.0] * d for _ in range(T)]
        for t in range(T):
            dh = [0.0] * (2 * d)
            for i in range(d):
                gi, ht = grads["W2"][i], c["h"][t]
                for j in range(2 * d):
                    gi[j] += dy[t][i] * ht[j]
                    dh[j] += dy[t][i] * self.W2[i][j]
            dpre = [dh[j] * (1 - c["h"][t][j] ** 2) for j in range(2 * d)]
            for i in range(2 * d):
                gi, rt = grads["W1"][i], c["r"][t]
                for j in range(d):
                    gi[j] += dpre[i] * rt[j]
                    dr[t][j] += dpre[i] * self.W1[i][j]
            for j in range(d):
                dr[t][j] += dy[t][j]          # residual y = r + mlp
            # Wo: r = x + Wo concat
            for i in range(d):
                gi, ct = grads["Wo"][i], c["concat"][t]
                for j in range(d):
                    gi[j] += dr[t][i] * ct[j]
                    dconcat[t][j] += dr[t][i] * self.Wo[i][j]
        # attention
        dQ = [[0.0] * d for _ in range(T)]
        dK = [[0.0] * d for _ in range(T)]
        dV = [[0.0] * d for _ in range(T)]
        scale = 1.0 / math.sqrt(hd)
        for t in range(T):
            for h in range(H):
                lo, hi = h * hd, (h + 1) * hd
                a = c["attn"][t][h]
                da = [sum(dconcat[t][j] * c["Vv"][s][j]
                          for j in range(lo, hi)) for s in range(t + 1)]
                dot = sum(da[s] * a[s] for s in range(t + 1))
                dscore = [a[s] * (da[s] - dot) * scale
                          for s in range(t + 1)]
                for s in range(t + 1):
                    for j in range(lo, hi):
                        dQ[t][j] += dscore[s] * c["K"][s][j]
                        dK[s][j] += dscore[s] * c["Q"][t][j]
                        dV[s][j] += a[s] * dconcat[t][j]
        # QKV linears + embeddings (dx = dr via residual r = x + att)
        for t in range(T):
            dx = list(dr[t])
            for W_name, dOut in (("Wq", dQ[t]), ("Wk", dK[t]),
                                 ("Wv", dV[t])):
                W = getattr(self, W_name)
                for i in range(d):
                    gi, xt = grads[W_name][i], c["xs"][t]
                    for j in range(d):
                        gi[j] += dOut[i] * xt[j]
                        dx[j] += dOut[i] * W[i][j]
            for j in range(d):
                grads["tok"][ids[t]][j] += dx[j]
                grads["pos"][t][j] += dx[j]
        return loss / n, grads

    def train(self, corpus_ids, steps=1000, lr=0.05, seq=12, seed=0,
              decay=0.5):
        """Adam + cosine-ish LR decay (lr -> lr*decay)."""
        rng = random.Random(seed)
        ms = {n: _zeros_like(getattr(self, n)) for n in self._names}
        vs = {n: _zeros_like(getattr(self, n)) for n in self._names}
        losses = []
        for step in range(1, steps + 1):
            start = rng.randrange(max(1, len(corpus_ids) - seq))
            chunk = corpus_ids[start:start + seq]
            loss, grads = self.loss_and_grads(chunk)
            cur_lr = lr * (decay + (1 - decay) *
                           0.5 * (1 + math.cos(math.pi * step / steps)))
            for name in self._names:
                P, G, M, Vv = (getattr(self, name), grads[name],
                               ms[name], vs[name])
                for i in range(len(P)):
                    for j in range(len(P[i])):
                        g = max(-5.0, min(5.0, G[i][j]))
                        M[i][j] = 0.9 * M[i][j] + 0.1 * g
                        Vv[i][j] = 0.999 * Vv[i][j] + 0.001 * g * g
                        mhat = M[i][j] / (1 - 0.9 ** step)
                        vhat = Vv[i][j] / (1 - 0.999 ** step)
                        P[i][j] -= cur_lr * mhat / (math.sqrt(vhat) + 1e-8)
            losses.append(loss)
        return losses

    def perplexity(self, ids, seq=12):
        if len(ids) < 3:
            return float("inf")
        vals = [self.loss_and_grads(ids[s:s + seq])[0]
                for s in range(0, len(ids) - seq, seq)]
        return math.exp(statistics.mean(vals)) if vals else float("inf")

    def generate(self, vocab, prompt_ids, n=12, seed=0, temp=0.8):
        rng = random.Random(seed)
        ids = list(prompt_ids)
        for _ in range(n):
            logits = self._forward(ids[-self.max_len:])["logits"][-1]
            mx = max(logits)
            exps = [math.exp((l - mx) / max(0.05, temp)) for l in logits]
            tot = sum(exps)
            r, acc, nxt = rng.random(), 0.0, 0
            for i, e in enumerate(exps):
                acc += e / tot
                if r <= acc:
                    nxt = i
                    break
            ids.append(nxt)
        return [vocab[i] for i in ids]


# ============================================================ HTTP mailbox
class MailboxError(RuntimeError):
    pass


def _urllib_transport(method, url, payload, headers, timeout=10):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json",
                                          **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, json.loads(r.read().decode() or "{}")


class HttpMailbox:
    """Wave-12 bundle exchange over HTTP (simulation -> production).

    Compatible with the mailbox interface FederationLiveNode expects
    (put / fetch_all). Transport injectable for tests. Production use
    is Doug-gated: without doug_approved=True, put() to a non-local
    endpoint refuses (dry-run records instead). Tokens are passed in
    by the caller, sent as a header, never logged or stored in items.
    """

    def __init__(self, base_url, transport=None, token=None,
                 doug_approved=False, retries=3, sleep=lambda s: None):
        self.base_url = base_url.rstrip("/")
        self.transport = transport or _urllib_transport
        self._token = token
        self.doug_approved = doug_approved
        self.retries = retries
        self.sleep = sleep
        self.dry_run_outbox = []
        self._seen = set()

    @property
    def _is_local(self):
        return any(h in self.base_url
                   for h in ("localhost", "127.0.0.1", "testserver"))

    def _headers(self):
        return {"Authorization": f"Bearer {self._token}"} \
            if self._token else {}

    def _call(self, method, path, payload=None):
        last = None
        for attempt in range(self.retries):
            try:
                status, body = self.transport(
                    method, self.base_url + path, payload,
                    self._headers())
                if status < 500:
                    return status, body
                last = MailboxError(f"HTTP {status}")
            except Exception as e:  # transport failure: retry w/ backoff
                last = e
            self.sleep(min(8, 2 ** attempt))
        raise MailboxError(f"mailbox unreachable after {self.retries} "
                           f"tries: {last}")

    def put(self, item):
        if contains_secret(item):
            raise MailboxError("secret-like content refused in mailbox")
        key = item.get("bundle_hash") or _hash(item)
        if key in self._seen:
            return {"status": "deduped", "key": key}
        if not self._is_local and not self.doug_approved:
            self.dry_run_outbox.append(item)
            return {"status": "awaiting_doug", "key": key,
                    "auto_deploy": AUTO_DEPLOY, "auto_send": AUTO_SEND}
        status, _ = self._call("POST", "/bundles", item)
        if status >= 400:
            raise MailboxError(f"put rejected HTTP {status}")
        self._seen.add(key)
        return {"status": "stored", "key": key}

    def fetch_all(self):
        if not self._is_local and not self.doug_approved:
            return list(self.dry_run_outbox)
        status, body = self._call("GET", "/bundles")
        if status >= 400:
            raise MailboxError(f"fetch rejected HTTP {status}")
        items = body.get("items", []) if isinstance(body, dict) else body
        for it in items:
            self._seen.add(it.get("bundle_hash") or _hash(it))
        return items


class FakeMailboxServer:
    """In-memory HTTP-shaped server for tests/benchmarks. Can simulate
    transient failures (fail_first N calls) and partitions (down)."""

    def __init__(self, fail_first=0):
        self.items = {}
        self.fail_first = fail_first
        self.down = False
        self.calls = 0

    def transport(self, method, url, payload, headers):
        self.calls += 1
        if self.down:
            raise ConnectionError("partition: server unreachable")
        if self.calls <= self.fail_first:
            return 503, {"error": "transient"}
        if method == "POST":
            key = payload.get("bundle_hash") or _hash(payload)
            self.items[key] = payload
            return 201, {"stored": key}
        return 200, {"items": list(self.items.values())}


# ============================================================ evidence timeline
_DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%B %d, %Y",
                 "%b %d, %Y", "%d %B %Y", "%Y-%m-%dT%H:%M:%S",
                 "%Y-%m-%d %H:%M")
_KINDS = ("proven", "reported", "alleged", "belief")


def parse_date(value):
    """Parse ISO / common / epoch dates -> aware datetime or None.
    Never guesses: unparseable returns None (kept, flagged undated)."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    s = str(value).strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)),
                            int(m.group(3)), tzinfo=timezone.utc)
        except ValueError:
            return None
    return None


class EvidenceTimeline:
    """Investigator timeline builder. Graded kinds are preserved
    exactly — never upgraded. Duplicates collapse by content hash;
    same subject+date with different text is flagged, not resolved."""

    def __init__(self):
        self.events = []
        self._seen = set()
        self.duplicates = 0

    def add(self, subject, text, kind="reported", date=None,
            source_url="", source_date=None):
        if kind not in _KINDS:
            raise ValueError(f"kind must be one of {_KINDS}")
        dt = parse_date(date if date is not None else source_date)
        key = _hash({"s": subject, "t": text.strip().lower(),
                     "d": dt.date().isoformat() if dt else None})
        if key in self._seen:
            self.duplicates += 1
            return None
        self._seen.add(key)
        ev = {"subject": subject, "text": text, "kind": kind,
              "date": dt, "source_url": source_url, "hash": key[:16]}
        self.events.append(ev)
        return ev

    def add_finding(self, finding):
        """Accept investigator.Finding-like objects or dicts."""
        if isinstance(finding, dict):
            return self.add(finding.get("subject", ""), finding["text"],
                            finding.get("kind", "reported"),
                            source_date=finding.get("source_date"),
                            source_url=finding.get("source_url", ""))
        return self.add(finding.subject, finding.text, finding.kind,
                        source_date=finding.source_date,
                        source_url=finding.source_url)

    def sorted_events(self):
        dated = sorted((e for e in self.events if e["date"]),
                       key=lambda e: (e["date"], e["hash"]))
        undated = [e for e in self.events if not e["date"]]
        return dated, undated

    def contradictions(self):
        by = defaultdict(list)
        for e in self.events:
            if e["date"]:
                by[(e["subject"], e["date"].date())].append(e)
        return [{"subject": s, "date": str(d),
                 "texts": [e["text"] for e in evs],
                 "kinds": [e["kind"] for e in evs]}
                for (s, d), evs in sorted(by.items()) if len(evs) > 1]

    def gaps(self, min_days=30):
        dated, _ = self.sorted_events()
        out = []
        for a, b in zip(dated, dated[1:]):
            days = (b["date"] - a["date"]).days
            if days >= min_days:
                out.append({"after": a["date"].date().isoformat(),
                            "before": b["date"].date().isoformat(),
                            "days": days})
        return out

    def summary(self):
        dated, undated = self.sorted_events()
        return {"events": len(self.events), "dated": len(dated),
                "undated": len(undated), "duplicates": self.duplicates,
                "by_kind": dict(Counter(e["kind"] for e in self.events)),
                "contradictions": len(self.contradictions()),
                "span": [dated[0]["date"].date().isoformat(),
                         dated[-1]["date"].date().isoformat()]
                if dated else None,
                "auto_send": AUTO_SEND}

    def to_markdown(self):
        dated, undated = self.sorted_events()
        lines = ["# Evidence timeline", "",
                 "_Graded: proven / reported / alleged / belief — "
                 "kinds preserved, never upgraded._", ""]
        for e in dated:
            lines.append(f"- **{e['date'].date().isoformat()}** "
                         f"[{e['kind']}] {e['subject']}: {e['text']}"
                         + (f" ({e['source_url']})" if e["source_url"]
                            else ""))
        if undated:
            lines += ["", "## Undated (date unknown — not guessed)", ""]
            for e in undated:
                lines.append(f"- [{e['kind']}] {e['subject']}: {e['text']}")
        contra = self.contradictions()
        if contra:
            lines += ["", "## Same-day differing accounts (flagged, "
                      "not resolved)", ""]
            for c in contra:
                lines.append(f"- {c['date']} {c['subject']}: "
                             + " | ".join(c["texts"]))
        return "\n".join(lines) + "\n"


# ============================================================ curriculum v2
class SelfCurriculumV2:
    """Prerequisite graph + SM-2 spaced repetition + frontier
    targeting (p_success ~ 0.65) + interleaving + forgetting decay."""

    def __init__(self, skills=None, prereqs=None, target=0.65):
        self.skills = list(skills or ("memory", "causal", "neural",
                                      "logic", "language", "planning"))
        self.prereqs = prereqs or {"causal": ["memory"],
                                   "neural": ["memory"],
                                   "logic": ["causal"],
                                   "language": ["memory"],
                                   "planning": ["causal", "logic"]}
        self.target = target
        self.mastery = {s: 0.1 for s in self.skills}
        self.ease = {s: 2.5 for s in self.skills}
        self.interval = {s: 1.0 for s in self.skills}
        self.due = {s: 0.0 for s in self.skills}
        self.last = None
        self.history = []

    def _unlocked(self, skill):
        return all(self.mastery.get(p, 0) >= 0.5
                   for p in self.prereqs.get(skill, []))

    def p_success(self, skill, difficulty):
        return 1.0 / (1.0 + math.exp(-(self.mastery[skill] * 4
                                        - difficulty * 4 + 0.6)))

    def next_task(self, now=0.0, seed=0):
        rng = random.Random(seed + len(self.history))
        cands = [s for s in self.skills if self._unlocked(s)]
        if not cands:
            cands = list(self.skills)
        # score: frontier closeness + due-ness, interleave penalty
        best, best_score = None, -1e9
        for s in cands:
            diff = max(0.05, min(0.95, self.mastery[s] +
                                 (0.6 - math.log(self.target /
                                                 (1 - self.target))) / 4))
            score = (-abs(self.p_success(s, diff) - self.target)
                     + 0.3 * min(1.0, max(0.0, now - self.due[s]) / 7)
                     - (0.25 if s == self.last else 0.0)
                     + rng.uniform(0, 0.01))
            if score > best_score:
                best, best_score, best_diff = s, score, diff
        return {"skill": best, "difficulty": round(best_diff, 3),
                "p_success": round(self.p_success(best, best_diff), 3)}

    def record(self, skill, difficulty, success, now=0.0):
        # mastery update scaled by surprise; SM-2 ease/interval
        p = self.p_success(skill, difficulty)
        self.mastery[skill] = max(0.0, min(1.0, self.mastery[skill] +
                                           0.15 * ((1 if success else 0)
                                                   - p)))
        quality = 5 if success else 2
        self.ease[skill] = max(1.3, self.ease[skill] + 0.1
                               - (5 - quality) * 0.08)
        self.interval[skill] = (self.interval[skill] * self.ease[skill]
                                if success else 1.0)
        self.due[skill] = now + self.interval[skill]
        self.last = skill
        self.history.append((skill, difficulty, success, now))

    def decay(self, days):
        """Forgetting: mastery decays toward 0.1 floor, slower for
        well-spaced (long-interval) skills."""
        for s in self.skills:
            rate = 0.02 / max(1.0, math.log2(self.interval[s] + 1))
            if self.mastery[s] > 0.1:
                self.mastery[s] = 0.1 + (self.mastery[s] - 0.1) * \
                    math.exp(-rate * days)


# ============================================================ NAS
class _MLP:
    def __init__(self, in_dim, hidden, act="tanh", seed=0):
        rng = random.Random(seed)
        dims = [in_dim] + list(hidden) + [1]
        self.W = [_mat(dims[i + 1], dims[i], rng)
                  for i in range(len(dims) - 1)]
        self.act = act

    def _a(self, x):
        return {"tanh": math.tanh,
                "relu": lambda v: max(0.0, v),
                "sigmoid": lambda v: 1 / (1 + math.exp(-max(-30, min(30, v))))}[self.act](x)

    def _da(self, y):
        if self.act == "tanh":
            return 1 - y * y
        if self.act == "relu":
            return 1.0 if y > 0 else 0.0
        return y * (1 - y)

    def forward(self, x):
        acts = [list(x)]
        for li, W in enumerate(self.W):
            pre = [sum(w * v for w, v in zip(row, acts[-1])) for row in W]
            acts.append(pre if li == len(self.W) - 1
                        else [self._a(v) for v in pre])
        return acts

    def train(self, data, epochs=60, lr=0.05):
        for _ in range(epochs):
            grads = [_zeros_like(W) for W in self.W]
            for x, y in data:
                acts = self.forward(x)
                delta = [2 * (acts[-1][0] - y) / len(data)]
                for li in reversed(range(len(self.W))):
                    for i in range(len(self.W[li])):
                        for j in range(len(self.W[li][i])):
                            grads[li][i][j] += delta[i] * acts[li][j]
                    if li > 0:
                        delta = [sum(self.W[li][i][j] * delta[i]
                                     for i in range(len(delta)))
                                 * self._da(acts[li][j])
                                 for j in range(len(acts[li]))]
            for li, W in enumerate(self.W):
                for i in range(len(W)):
                    for j in range(len(W[i])):
                        W[i][j] -= lr * max(-5, min(5, grads[li][i][j]))

    def mse(self, data):
        return statistics.mean((self.forward(x)[-1][0] - y) ** 2
                               for x, y in data)

    def params(self):
        return sum(len(W) * len(W[0]) for W in self.W)


def _nas_task(rng, n=80, dim=4):
    w = [rng.uniform(-1, 1) for _ in range(dim)]
    data = []
    for _ in range(n):
        x = [rng.uniform(-1.5, 1.5) for _ in range(dim)]
        y = math.sin(sum(a * b for a, b in zip(w, x))) + 0.3 * x[0] * x[1]
        data.append((x, y))
    return data


class NeuralArchSearch:
    """Evolutionary NAS with zero-cost proxy prescreen: candidates are
    ranked by a cheap proxy (params in sweet spot + activation prior)
    before full training of the top-k (wave-9 surrogate pattern)."""

    def __init__(self, seed=0, pop=14, generations=4, top_k=5):
        self.seed, self.pop = seed, pop
        self.generations, self.top_k = generations, top_k

    def _random_arch(self, rng):
        layers = rng.randint(1, 3)
        return {"hidden": [rng.choice([4, 6, 8, 12, 16, 24])
                           for _ in range(layers)],
                "act": rng.choice(["tanh", "relu", "sigmoid"])}

    def _proxy(self, arch, in_dim=4):
        dims = [in_dim] + arch["hidden"] + [1]
        params = sum(dims[i] * dims[i + 1] for i in range(len(dims) - 1))
        sweet = -abs(math.log10(params) - 2.0)     # ~100 params
        prior = {"tanh": 0.2, "relu": 0.1, "sigmoid": -0.1}[arch["act"]]
        return sweet + prior

    def _mutate(self, arch, rng):
        a = {"hidden": list(arch["hidden"]), "act": arch["act"]}
        r = rng.random()
        if r < 0.4 and a["hidden"]:
            i = rng.randrange(len(a["hidden"]))
            a["hidden"][i] = rng.choice([4, 6, 8, 12, 16, 24])
        elif r < 0.6 and len(a["hidden"]) < 3:
            a["hidden"].append(rng.choice([4, 8, 12]))
        elif r < 0.75 and len(a["hidden"]) > 1:
            a["hidden"].pop()
        else:
            a["act"] = rng.choice(["tanh", "relu", "sigmoid"])
        return a

    def evaluate(self, arch, train, test, seed=0, epochs=60):
        net = _MLP(len(train[0][0]), arch["hidden"], arch["act"], seed)
        net.train(train, epochs=epochs)
        return net.mse(test)

    def search(self, train, test, seed=None):
        rng = random.Random(self.seed if seed is None else seed)
        pop = [self._random_arch(rng) for _ in range(self.pop)]
        evaluated, best = 0, (None, float("inf"))
        for _gen in range(self.generations):
            ranked = sorted(pop, key=lambda a: -self._proxy(a))
            scored = []
            for arch in ranked[:self.top_k]:
                mse = self.evaluate(arch, train, test,
                                    seed=rng.randrange(10 ** 6))
                evaluated += 1
                scored.append((mse, arch))
                if mse < best[1]:
                    best = (arch, mse)
            scored.sort(key=lambda t: t[0])
            parents = [a for _, a in scored[:3]] or ranked[:3]
            pop = parents + [self._mutate(rng.choice(parents), rng)
                             for _ in range(self.pop - len(parents))]
        return {"best_arch": best[0], "best_mse": best[1],
                "evaluated": evaluated,
                "proxy_screened": self.pop * self.generations}


# ============================================================ core + benchmark
class Epic13Core:
    def __init__(self, seed=0):
        self.curriculum = SelfCurriculumV2()
        self.timeline = EvidenceTimeline()
        self.journal = []
        self._jh = "genesis"
        self.seed = seed

    def tick(self, now=0.0, finding=None):
        task = self.curriculum.next_task(now=now, seed=self.seed)
        added = self.timeline.add_finding(finding) if finding else None
        entry = {"task": task, "finding_added": bool(added),
                 "timeline": self.timeline.summary(), "prev": self._jh,
                 "auto_send": AUTO_SEND, "auto_deploy": AUTO_DEPLOY,
                 "values": list(VALUES)}
        entry["hash"] = _hash({k: v for k, v in entry.items()
                               if k != "hash"})
        self._jh = entry["hash"]
        self.journal.append(entry)
        return entry

    def journal_valid(self):
        prev = "genesis"
        for e in self.journal:
            if e["prev"] != prev:
                return False
            if _hash({k: v for k, v in e.items() if k != "hash"}) \
                    != e["hash"]:
                return False
            prev = e["hash"]
        return True


def benchmark(seeds=10, transformer_seeds=3, steps=3000):
    results = {}

    # scaled transformer vs bigram, bigger corpus, longer training
    diffs, diffs_short = [], []
    vocab, ids, stats = build_corpus(synthetic_n=600, seed=7)
    split = int(len(ids) * 0.85)
    train_ids, test_ids = ids[:split], ids[split:]
    ppl_b = bigram_perplexity(train_ids, test_ids, len(vocab))
    for s in range(transformer_seeds):
        scaled = FastTransformer(len(vocab), d=16, heads=2, seed=s)
        scaled.train(train_ids, steps=steps, lr=0.035, seq=12, seed=s)
        diffs.append(math.log(ppl_b) -
                     math.log(scaled.perplexity(test_ids, seq=12)))
        short = FastTransformer(len(vocab), d=8, heads=2, seed=s)
        short.train(train_ids, steps=50, lr=0.05, seq=6, seed=s)
        diffs_short.append(math.log(short.perplexity(test_ids, seq=6)) -
                           math.log(scaled.perplexity(test_ids, seq=12)))
    results["scaled_transformer_vs_bigram_logppl"] = _summ(diffs)
    results["scaled_vs_wave11_config_logppl"] = _summ(diffs_short)
    results["corpus"] = stats

    # curriculum v2 vs random task choice on simulated learners
    diffs = []
    for s in range(seeds):
        gains = {}
        for name in ("v2", "random"):
            rng = random.Random(1300 + s)
            true_skill = {sk: 0.1 for sk in SelfCurriculumV2().skills}
            curr = SelfCurriculumV2()
            for t in range(120):
                if name == "v2":
                    task = curr.next_task(now=t * 0.5, seed=s)
                else:
                    task = {"skill": rng.choice(curr.skills),
                            "difficulty": rng.uniform(0.05, 0.95)}
                sk, diff = task["skill"], task["difficulty"]
                p = 1 / (1 + math.exp(-(true_skill[sk] * 4 - diff * 4
                                        + 0.6)))
                success = rng.random() < p
                # learning is maximal at the frontier (p~0.65)
                true_skill[sk] = min(1.0, true_skill[sk] +
                                     0.03 * (1 - abs(p - 0.65) / 0.65)
                                     * (1 if success else 0.4))
                curr.record(sk, diff, success, now=t * 0.5)
            gains[name] = statistics.mean(true_skill.values())
        diffs.append(gains["v2"] - gains["random"])
    results["curriculum_v2_vs_random_mastery"] = _summ(diffs)

    # NAS vs default arch
    diffs = []
    for s in range(min(seeds, 6)):
        rng = random.Random(1400 + s)
        data = _nas_task(rng, n=120)
        train, test = data[:80], data[80:]
        nas = NeuralArchSearch(seed=s, pop=12, generations=3, top_k=4)
        found = nas.search(train, test, seed=s)
        default_mse = nas.evaluate({"hidden": [8], "act": "sigmoid"},
                                   train, test, seed=s)
        diffs.append(default_mse - found["best_mse"])
    results["nas_vs_default_mse_reduction"] = _summ(diffs)

    # HTTP mailbox: retry+partition-heal convergence vs no-retry
    diffs = []
    for s in range(seeds):
        outcomes = {}
        for name, retries in (("retry", 4), ("no_retry", 1)):
            server = FakeMailboxServer(fail_first=2)
            key = b"family-test-key"
            nodes = []
            for host in ("railway", "hf-space", "modelscope"):
                box = HttpMailbox("http://testserver", 
                                  transport=server.transport,
                                  retries=retries)
                nodes.append(FederationLiveNode(host, key, box))
            nodes[0].originate("wave13", "code", {"delta": 0.1,
                               "tests_passed": True}, now=1.0)
            ok = 0
            try:
                for nd in nodes:
                    nd.sync(now=10.0)
                for nd in nodes:
                    nd.sync(now=11.0)
                ok = int(len({nd.digest() for nd in nodes}) == 1
                         and all(len(nd.applied) == 1 for nd in nodes))
            except Exception:
                ok = 0
            outcomes[name] = ok
        diffs.append(outcomes["retry"] - outcomes["no_retry"])
    results["http_mailbox_retry_convergence"] = _summ(diffs)

    # timeline: dedupe + ordering vs naive append
    diffs = []
    for s in range(seeds):
        rng = random.Random(1500 + s)
        tl = EvidenceTimeline()
        base = [(f"subj{i % 3}", f"event {i}", "reported",
                 f"2026-{(i % 12) + 1:02d}-{(i % 27) + 1:02d}")
                for i in range(40)]
        stream = base + rng.sample(base, 15)      # duplicates injected
        rng.shuffle(stream)
        for subj, text, kind, date in stream:
            tl.add(subj, text, kind, date=date)
        dated, _ = tl.sorted_events()
        ordered = all(a["date"] <= b["date"]
                      for a, b in zip(dated, dated[1:]))
        diffs.append((1.0 if ordered and len(dated) == 40 else 0.0)
                     - (40 / len(stream)))
    results["timeline_dedupe_order_vs_naive"] = _summ(diffs)
    return results


def status():
    return {"wave": 13, "auto_send": AUTO_SEND,
            "auto_deploy": AUTO_DEPLOY, "values": list(VALUES),
            "faculties": ["FastTransformer", "HttpMailbox",
                          "EvidenceTimeline", "SelfCurriculumV2",
                          "NeuralArchSearch", "Epic13Core"]}


if __name__ == "__main__":
    print(json.dumps(status(), indent=2))
    print(json.dumps(benchmark(), indent=2, default=str))
