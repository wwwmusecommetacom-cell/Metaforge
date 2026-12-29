import math
import unittest

from wave13_epic import (
    AUTO_DEPLOY, AUTO_SEND, Epic13Core, EvidenceTimeline, FakeMailboxServer,
    FastTransformer, HttpMailbox, MailboxError, NeuralArchSearch,
    SelfCurriculumV2, build_corpus, parse_date, status,
    synthetic_grammar)
from wave12_federation_live import FederationLiveNode

KEY = b"family-test-key"


class TestTransformer(unittest.TestCase):
    def test_gradient_check(self):
        m = FastTransformer(9, d=4, heads=2, max_len=8, seed=1)
        ids = [1, 3, 2, 5, 3, 7]
        loss, grads = m.loss_and_grads(ids)
        eps = 1e-6
        for name, i, j in (("Wq", 0, 1), ("W1", 2, 0), ("head", 3, 2),
                           ("tok", 3, 1), ("Wo", 1, 3), ("Wv", 2, 2)):
            P = getattr(m, name)
            orig = P[i][j]
            P[i][j] = orig + eps
            lp, _ = m.loss_and_grads(ids)
            P[i][j] = orig - eps
            lm, _ = m.loss_and_grads(ids)
            P[i][j] = orig
            numeric = (lp - lm) / (2 * eps)
            self.assertAlmostEqual(numeric, grads[name][i][j], delta=1e-4,
                                   msg=f"{name}[{i}][{j}]")

    def test_training_reduces_loss_and_beats_chance(self):
        vocab, ids, stats = build_corpus(synthetic_n=300, seed=3)
        m = FastTransformer(len(vocab), d=12, heads=2, seed=0)
        losses = m.train(ids, steps=250, lr=0.05, seq=10, seed=0)
        self.assertLess(sum(losses[-20:]) / 20, sum(losses[:20]) / 20)
        self.assertLess(m.perplexity(ids, seq=10), len(vocab))

    def test_corpus_and_grammar(self):
        words = synthetic_grammar(50, seed=0)
        self.assertIn(".", words)
        vocab, ids, stats = build_corpus(["God first, mental privacy."],
                                         synthetic_n=50)
        self.assertEqual(stats["tokens"], len(ids))
        self.assertLessEqual(len(vocab), 64)

    def test_generate(self):
        vocab, ids, _ = build_corpus(synthetic_n=50, seed=0)
        m = FastTransformer(len(vocab), d=8, heads=2, seed=0)
        out = m.generate(vocab, ids[:3], n=5, seed=0)
        self.assertEqual(len(out), 8)


class TestHttpMailbox(unittest.TestCase):
    def test_put_fetch_dedupe(self):
        server = FakeMailboxServer()
        box = HttpMailbox("http://testserver", transport=server.transport)
        item = {"kind": "enhancement", "bundle_hash": "abc", "bundle": {}}
        self.assertEqual(box.put(item)["status"], "stored")
        self.assertEqual(box.put(item)["status"], "deduped")
        self.assertEqual(len(box.fetch_all()), 1)

    def test_retry_recovers_transient(self):
        server = FakeMailboxServer(fail_first=2)
        box = HttpMailbox("http://testserver", transport=server.transport,
                          retries=4)
        self.assertEqual(box.put({"bundle_hash": "x"})["status"], "stored")

    def test_partition_raises_after_retries(self):
        server = FakeMailboxServer()
        server.down = True
        box = HttpMailbox("http://testserver", transport=server.transport,
                          retries=2)
        with self.assertRaises(MailboxError):
            box.put({"bundle_hash": "x"})

    def test_production_doug_gated(self):
        box = HttpMailbox("https://example.com/mailbox")
        out = box.put({"bundle_hash": "y", "bundle": {}})
        self.assertEqual(out["status"], "awaiting_doug")
        self.assertFalse(out["auto_deploy"])
        self.assertEqual(len(box.dry_run_outbox), 1)

    def test_secret_refused(self):
        server = FakeMailboxServer()
        box = HttpMailbox("http://testserver", transport=server.transport)
        with self.assertRaises(MailboxError):
            box.put({"bundle_hash": "z", "api_key": "sk-live-123456789"})

    def test_federation_converges_over_http(self):
        server = FakeMailboxServer(fail_first=1)
        nodes = [FederationLiveNode(h, KEY, HttpMailbox(
            "http://testserver", transport=server.transport, retries=4))
            for h in ("railway", "hf-space", "modelscope")]
        nodes[0].originate("wave13", "code",
                           {"delta": 0.1, "tests_passed": True}, now=1.0)
        for nd in nodes:
            nd.sync(now=10.0)
        for nd in nodes:
            nd.sync(now=11.0)
        self.assertEqual(len({nd.digest() for nd in nodes}), 1)
        self.assertTrue(all(len(nd.applied) == 1 for nd in nodes))
        self.assertTrue(all(q["status"] == "awaiting_doug"
                            for nd in nodes for q in nd.approval_queue))


class TestTimeline(unittest.TestCase):
    def test_parse_dates(self):
        self.assertEqual(parse_date("2026-12-21").day, 21)
        self.assertEqual(parse_date("December 21, 2026").month, 12)
        self.assertEqual(parse_date("12/21/2026").year, 2026)
        self.assertIsNone(parse_date("sometime last spring"))
        self.assertIsNone(parse_date(None))

    def test_dedupe_sort_kinds_preserved(self):
        tl = EvidenceTimeline()
        tl.add("TJ", "filed", "proven", date="2026-01-05")
        tl.add("TJ", "filed", "proven", date="2026-01-05")   # duplicate
        tl.add("Doug", "believes Musk behind it", "belief",
               date="2025-06-01")
        tl.add("Doug", "undated note", "reported")
        s = tl.summary()
        self.assertEqual(s["events"], 3)
        self.assertEqual(s["duplicates"], 1)
        self.assertEqual(s["by_kind"]["belief"], 1)   # never upgraded
        dated, undated = tl.sorted_events()
        self.assertEqual(dated[0]["kind"], "belief")
        self.assertEqual(len(undated), 1)
        md = tl.to_markdown()
        self.assertIn("[belief]", md)
        self.assertIn("Undated", md)

    def test_contradictions_and_gaps_flagged(self):
        tl = EvidenceTimeline()
        tl.add("Org", "revenue 85k", "reported", date="2026-01-01")
        tl.add("Org", "revenue 113k", "reported", date="2026-01-01")
        tl.add("Org", "later filing", "proven", date="2026-06-01")
        self.assertEqual(len(tl.contradictions()), 1)
        self.assertTrue(tl.gaps(min_days=30))

    def test_bad_kind_rejected(self):
        with self.assertRaises(ValueError):
            EvidenceTimeline().add("x", "y", "certain")


class TestCurriculum(unittest.TestCase):
    def test_prereqs_gate(self):
        c = SelfCurriculumV2()
        for t in range(30):
            task = c.next_task(now=t, seed=t)
            if task["skill"] == "planning":
                self.assertGreaterEqual(c.mastery["logic"], 0.5)
            c.record(task["skill"], task["difficulty"], True, now=t)

    def test_frontier_targeting(self):
        c = SelfCurriculumV2()
        task = c.next_task(now=0)
        self.assertAlmostEqual(task["p_success"], 0.65, delta=0.15)

    def test_spaced_repetition_and_decay(self):
        c = SelfCurriculumV2()
        c.record("memory", 0.2, True, now=0)
        self.assertGreater(c.interval["memory"], 1.0)
        c.record("memory", 0.2, False, now=1)
        self.assertEqual(c.interval["memory"], 1.0)
        c.mastery["memory"] = 0.8
        before = c.mastery["memory"]
        c.decay(60)
        self.assertLess(c.mastery["memory"], before)


class TestNAS(unittest.TestCase):
    def test_search_finds_reasonable_arch(self):
        from wave13_epic import _nas_task
        import random
        data = _nas_task(random.Random(0), n=120)
        nas = NeuralArchSearch(seed=0, pop=10, generations=2, top_k=3)
        out = nas.search(data[:80], data[80:], seed=0)
        self.assertIsNotNone(out["best_arch"])
        self.assertTrue(math.isfinite(out["best_mse"]))
        self.assertLess(out["evaluated"], out["proxy_screened"])


class TestCore(unittest.TestCase):
    def test_tick_and_journal(self):
        core = Epic13Core(seed=0)
        out = core.tick(now=0.0, finding={
            "subject": "TJ", "text": "IRS filing", "kind": "proven",
            "source_date": "2022-09-01", "source_url": "https://irs.gov"})
        self.assertTrue(out["finding_added"])
        self.assertFalse(out["auto_send"])
        self.assertFalse(out["auto_deploy"])
        core.tick(now=1.0)
        self.assertTrue(core.journal_valid())

    def test_status_gates(self):
        s = status()
        self.assertFalse(AUTO_SEND)
        self.assertFalse(AUTO_DEPLOY)
        self.assertIn("god_first", s["values"])


if __name__ == "__main__":
    unittest.main()
