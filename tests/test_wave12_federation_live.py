import unittest

from wave12_federation_live import (
    AUTO_DEPLOY, AUTO_SEND, BundleError, EnhancementBundle,
    FederationLiveNode, HealthPoller, HostRegistry, benchmark,
    contains_secret, default_hosts, make_bundle, merge_enhancements,
)
from federation import MemoryMailbox

KEY = b"family-test-key"


def node(host, box=None, reg=None):
    return FederationLiveNode(host, KEY, box or MemoryMailbox(), reg)


class TestHosts(unittest.TestCase):
    def test_registry_defaults(self):
        reg = HostRegistry(default_hosts(now=100.0))
        ids = set(reg.hosts)
        self.assertTrue({"railway", "hf-space", "modelscope",
                         "github-actions", "framagit", "codeberg"} <= ids)
        self.assertEqual(reg.hosts["framagit"].status, "pending")
        self.assertIn("/health", reg.hosts["railway"].health_url)

    def test_leader_election_priority(self):
        reg = HostRegistry(default_hosts(now=100.0))
        self.assertEqual(reg.elect_leader(100.0).host_id, "railway")

    def test_leader_failover_when_stale(self):
        reg = HostRegistry(default_hosts(now=0.0))
        reg.heartbeat("hf-space", 1000.0)
        self.assertEqual(reg.elect_leader(1000.0).host_id, "hf-space")

    def test_no_leader_when_all_stale(self):
        reg = HostRegistry(default_hosts(now=0.0))
        self.assertIsNone(reg.elect_leader(10_000.0))


class TestBundle(unittest.TestCase):
    def test_sign_verify_roundtrip(self):
        b = make_bundle("wave", "railway", "code", {"delta": 0.1},
                        family_key=KEY)
        self.assertTrue(b.verify(KEY))
        self.assertTrue(EnhancementBundle.from_dict(b.to_dict()).verify(KEY))

    def test_tamper_rejected(self):
        b = make_bundle("wave", "railway", "code", {"delta": 0.1},
                        family_key=KEY)
        d = b.to_dict(); d["benchmark"] = {"delta": 99}
        self.assertFalse(EnhancementBundle.from_dict(d).verify(KEY))

    def test_wrong_key_rejected(self):
        b = make_bundle("wave", "railway", "code", {}, family_key=KEY)
        self.assertFalse(b.verify(b"other"))

    def test_secret_refused(self):
        with self.assertRaises(BundleError):
            make_bundle("x", "railway", "c",
                        {"api_key": "sk-1234567890abcdef"}, family_key=KEY)
        self.assertTrue(contains_secret({"token": "abc"}))

    def test_files_hashed_not_code(self):
        b = make_bundle("x", "railway", "c", {}, files={"a.py": "print(1)"},
                        family_key=KEY)
        self.assertNotIn("print", str(b.to_dict()))


class TestPropagation(unittest.TestCase):
    def test_publish_pull_apply(self):
        box = MemoryMailbox()
        a, b = node("railway", box), node("hf-space", box)
        a.originate("enh", "code", {"delta": 0.05, "tests_passed": True})
        a.publish()
        self.assertEqual(b.pull()["got"], 1)
        out = b.apply_staged()
        self.assertEqual(len(out["applied"]), 1)
        # external deploy queued for Doug, never auto
        self.assertEqual(b.approval_queue[0]["status"], "awaiting_doug")
        self.assertFalse(AUTO_DEPLOY); self.assertFalse(AUTO_SEND)

    def test_regressing_bundle_not_applied(self):
        box = MemoryMailbox()
        a, b = node("railway", box), node("hf-space", box)
        a.originate("bad", "code", {"delta": -0.5, "tests_passed": True})
        a.publish(); b.pull()
        self.assertEqual(b.apply_staged()["applied"], [])

    def test_forged_bundle_rejected(self):
        box = MemoryMailbox()
        b = node("hf-space", box)
        forged = make_bundle("evil", "railway", "c", {"delta": 1},
                             family_key=b"attacker")
        box.put({"kind": "enhancement", "bundle_hash": "forged1",
                 "bundle": forged.to_dict()})
        self.assertEqual(b.pull()["rejected"], 1)
        self.assertEqual(len(b.enhancements), 0)

    def test_crdt_merge_commutative_idempotent(self):
        b1 = make_bundle("a", "railway", "1", {"delta": 0.1}, family_key=KEY)
        b2 = make_bundle("b", "hf-space", "2", {"delta": 0.2}, family_key=KEY)
        m1, _ = merge_enhancements({b1.bundle_id: b1}, {b2.bundle_id: b2})
        m2, _ = merge_enhancements({b2.bundle_id: b2}, {b1.bundle_id: b1})
        self.assertEqual(set(m1), set(m2))
        m3, _ = merge_enhancements(m1, m1)
        self.assertEqual(set(m3), set(m1))

    def test_dashboard(self):
        n = node("railway")
        n.originate("e", "c", {"delta": 0.1, "tests_passed": True})
        n.apply_staged()
        d = n.dashboard(now=0.0)
        self.assertEqual(d["applied"], 1)
        self.assertEqual(d["pending_doug_approvals"], 1)
        self.assertFalse(d["auto_deploy"])


class TestHealth(unittest.TestCase):
    def test_poller_injectable_ok(self):
        reg = HostRegistry(default_hosts(now=0.0))
        poller = HealthPoller(fetcher=lambda url: (200, '{"status":"ok"}'))
        res = {r["host"]: r for r in poller.poll_all(reg)}
        self.assertTrue(res["railway"]["ok"])
        self.assertFalse(res["hf-space"]["checked"])

    def test_poller_failure_is_data(self):
        reg = HostRegistry(default_hosts(now=0.0))
        def boom(url):
            raise OSError("down")
        res = {r["host"]: r for r in HealthPoller(boom).poll_all(reg)}
        self.assertFalse(res["railway"]["ok"])


class TestBenchmark(unittest.TestCase):
    def test_benchmark_converges(self):
        r = benchmark(seeds=10)
        self.assertEqual(r["federation"]["coverage_mean"], 1.0)
        self.assertEqual(r["federation"]["identical_digest_rate"], 1.0)
        self.assertGreater(
            r["federation_vs_no-sync"]["coverage_delta_mean"], 0.5)
        self.assertIn("caveat", r)


if __name__ == "__main__":
    unittest.main()
