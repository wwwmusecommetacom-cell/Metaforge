import tempfile
import unittest

from federation import (Bundle, DirectoryMailbox, FederatedState,
                        FederationNode, GitHubBranchMailbox,
                        HFDatasetMailbox, IDENTITY_FINGERPRINT,
                        MemoryMailbox, merge_states, redact,
                        simulate_three_hosts)

KEY = b"family-test-key-not-a-real-secret"


def node(host, mailbox=None):
    return FederationNode(host, KEY, mailbox or MemoryMailbox())


class TestIdentityAndBundles(unittest.TestCase):
    def test_shared_identity(self):
        n = node("hf-space")
        bundle = n.make_bundle(now=100)
        self.assertEqual(bundle.identity, IDENTITY_FINGERPRINT)
        self.assertTrue(bundle.verify(KEY))

    def test_tampered_bundle_refused(self):
        mailbox = MemoryMailbox()
        a, b = node("a", mailbox), node("b", mailbox)
        a.record_journal("hello", tick=1)
        a.publish(now=100)
        raw = list(mailbox.bundles.values())[0]
        raw["state"]["journal"]["evil"] = {"note": "forged"}
        out = b.pull()
        self.assertEqual(out["rejected"], 1)
        self.assertNotIn("evil", b.state.journal)

    def test_wrong_genesis_refused(self):
        bundle = node("a").make_bundle(now=1)
        bundle.identity = "someone-else"
        bundle.sign(KEY)
        with self.assertRaises(ValueError):
            bundle.verify(KEY)

    def test_secrets_redacted_before_signing(self):
        mailbox = MemoryMailbox()
        a = node("a", mailbox)
        a.record_journal("token=abc123secretvalue", tick=1)
        a.state.scalars["api_key"] = {"value": "xyz",
                                      "updated_by": "a",
                                      "updated_at": 1}
        out = a.publish(now=100)
        self.assertGreater(out["redactions"], 0)
        raw = str(list(mailbox.bundles.values())[0])
        self.assertNotIn("abc123secretvalue", raw)
        self.assertNotIn("xyz", raw)

    def test_redact_mental_privacy(self):
        clean, n = redact("we can read their thoughts")
        self.assertEqual(n, 1)
        self.assertNotIn("read their thoughts", clean)


class TestMerge(unittest.TestCase):
    def test_belief_merge_weighted_grade_not_upgraded(self):
        a, b = FederatedState(), FederatedState()
        a.beliefs["p"] = {"credence": 0.99, "grade": "proven",
                          "evidence_count": 4, "updated_by": "hf",
                          "updated_at": 100}
        b.beliefs["p"] = {"credence": 0.9, "grade": "reported",
                          "evidence_count": 2, "updated_by": "render",
                          "updated_at": 120}
        m = merge_states(a, b)
        self.assertEqual(m.beliefs["p"]["grade"], "proven")
        self.assertAlmostEqual(m.beliefs["p"]["credence"],
                               (0.99 * 4 + 0.9 * 2) / 6, places=3)
        self.assertEqual(m.beliefs["p"]["merged_from"],
                         ["hf", "render"])

    def test_merge_idempotent_and_commutative(self):
        a, b = FederatedState(), FederatedState()
        a.beliefs["p"] = {"credence": 0.8, "grade": "reported",
                          "evidence_count": 2, "updated_by": "hf",
                          "updated_at": 1}
        b.beliefs["p"] = {"credence": 0.6, "grade": "alleged",
                          "evidence_count": 1, "updated_by": "render",
                          "updated_at": 2}
        ab = merge_states(a, b)
        ba = merge_states(b, a)
        self.assertEqual(ab.digest(), ba.digest())
        self.assertEqual(merge_states(ab, b).digest(), ab.digest())

    def test_approval_decision_never_undecided(self):
        a, b = FederatedState(), FederatedState()
        a.approvals["i"] = {"action": "post", "detail": "d",
                            "status": "approved_by_doug"}
        b.approvals["i"] = {"action": "post", "detail": "d",
                            "status": "awaiting_doug_approval"}
        m = merge_states(a, b)
        self.assertEqual(m.approvals["i"]["status"],
                         "approved_by_doug")

    def test_scalar_last_writer_with_provenance(self):
        a, b = FederatedState(), FederatedState()
        a.scalars["fitness"] = {"value": 0.9, "updated_by": "hf",
                                "updated_at": 10}
        b.scalars["fitness"] = {"value": 0.96,
                                "updated_by": "render",
                                "updated_at": 20}
        m = merge_states(a, b)
        self.assertEqual(m.scalars["fitness"]["value"], 0.96)
        self.assertEqual(m.scalars["fitness"]["updated_by"],
                         "render")


class TestSync(unittest.TestCase):
    def test_three_host_convergence(self):
        r = simulate_three_hosts()
        self.assertTrue(r["converged"], r["digests_after"])
        self.assertEqual(len(set(r["digests_before"].values())), 3)

    def test_offline_tolerance_and_flush(self):
        mailbox = MemoryMailbox()
        a, b = node("a", mailbox), node("b", mailbox)
        mailbox.online = False
        a.record_journal("offline thought", tick=1)
        out = a.publish(now=100)
        self.assertTrue(out["queued"])
        self.assertFalse(b.pull()["online"])
        mailbox.online = True
        a.sync(now=200)
        b.sync(now=201)
        self.assertEqual(len(b.state.journal), 1)

    def test_directory_mailbox(self):
        with tempfile.TemporaryDirectory() as d:
            mailbox = DirectoryMailbox(d)
            a, b = node("a", mailbox), node("b", mailbox)
            a.record_tool("residual_analyzer")
            a.sync(now=100)
            b.sync(now=101)
            self.assertIn("residual_analyzer", b.state.tools)

    def test_github_and_hf_mailbox_adapters(self):
        store = {}
        gh = GitHubBranchMailbox(
            put_file=lambda p, c: store.__setitem__(p, c),
            list_files=lambda: list(store),
            get_file=lambda p: store[p])
        a, b = node("a", gh), node("b", gh)
        a.record_evidence("claim", "proven", "court")
        a.sync(now=100)
        b.sync(now=101)
        self.assertEqual(len(b.state.evidence), 1)

        store2 = {}
        hf = HFDatasetMailbox(
            upload=lambda p, c: store2.__setitem__(p, c),
            list_files=lambda: list(store2),
            download=lambda p: store2[p])
        c, d = node("c", hf), node("d", hf)
        c.queue_approval("post", "warning")
        c.sync(now=100)
        d.sync(now=101)
        self.assertEqual(d.status(now=101)["approvals_waiting"], 1)


if __name__ == "__main__":
    unittest.main()
