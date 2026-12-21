"""Offline tests for investigator.py -- fixtures only, no network."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import investigator as inv


class FakeTransport(inv.Transport):
    def __init__(self, routes):
        super().__init__(min_interval=0)
        self.routes = routes

    def get(self, url, data=None, headers=None):
        for key, payload in self.routes.items():
            if key in url:
                return payload if isinstance(payload, bytes) \
                    else json.dumps(payload).encode()
        raise AssertionError(f"unexpected URL in offline test: {url}")


class TestEpistemics(unittest.TestCase):
    def test_proven_requires_primary_source(self):
        with self.assertRaises(ValueError):
            inv.Finding("X", "claim", "proven", "https://someblog.example/post")

    def test_alleged_on_primary_host_stays_alleged(self):
        f = inv.Finding("X", "critic alleges Y", "alleged",
                        "https://law.justia.com/cases/x.html")
        self.assertEqual(f.kind, "alleged")

    def test_classify(self):
        self.assertEqual(inv.classify_source(
            "https://www.courtlistener.com/docket/1/"), "proven")
        self.assertEqual(inv.classify_source(
            "https://www.reuters.com/world/x"), "reported")
        self.assertEqual(inv.classify_source(
            "https://randomblog.example/x"), "alleged")

    def test_pii_redacted(self):
        f = inv.Finding("X", "call 555-123-4567 or a@b.com at "
                        "123 Main Street", "alleged", "https://x.example/")
        self.assertNotIn("555-123-4567", f.text)
        self.assertNotIn("a@b.com", f.text)
        self.assertNotIn("123 Main Street", f.text)

    def test_alias_resolution(self):
        self.assertEqual(inv.resolve_entity("Richard Lighthouse"),
                         "Winter Owen Calvert")
        self.assertIsNone(inv.resolve_entity("Nobody"))


class TestChain(unittest.TestCase):
    def test_seed_chain_valid_and_tamper_evident(self):
        chain = inv.seed_chain()
        self.assertTrue(chain.verify())
        self.assertGreaterEqual(len(chain.by_kind("proven")), 4)
        chain.findings[0].text = "edited silently"
        self.assertFalse(chain.verify())

    def test_claim_ledger_bridge_never_upgrades(self):
        ledger = inv.seed_chain().to_claim_ledger()
        alleged = [c for c in ledger.claims.values()
                   if c.text.startswith("[ALLEGED]")]
        self.assertTrue(alleged)
        self.assertTrue(all(c.kind == "reported" for c in alleged))


class TestAdaptersOffline(unittest.TestCase):
    def test_courtlistener_parser(self):
        payload = {"results": [{"caseName": "Christiana v. Calvert",
                                "court": "Arizona Court of Appeals",
                                "dateFiled": "2025-03-11",
                                "absolute_url": "/opinion/1/x/"}]}
        t = FakeTransport({"courtlistener": payload})
        out = inv.courtlistener_search(t, "Calvert", "Winter Owen Calvert")
        self.assertEqual(out[0].kind, "proven")
        self.assertIn("Christiana v. Calvert", out[0].text)

    def test_propublica_parser(self):
        payload = {"organization": {"name": "Targeted Justice Inc",
                                    "ein": "884013099", "city": "Houston",
                                    "state": "TX", "ruling_date": "2022-09"},
                   "filings_with_data": [{"tax_prd_yr": 2024,
                                          "totrevenue": 113480,
                                          "totfuncexpns": 90000}]}
        t = FakeTransport({"propublica": payload})
        out = inv.propublica_org(t, "88-4013099", "Targeted Justice Inc")
        self.assertEqual(len(out), 2)
        self.assertIn("113,480", out[1].text)

    def test_usaspending_parser(self):
        payload = {"results": [{"Recipient Name": "Space Exploration "
                                "Technologies Corp", "Award Amount": 1e9,
                                "Awarding Agency": "NASA",
                                "Award ID": "NNK1", "Start Date": "2021-04-16",
                                "generated_internal_id": "CONT_AWD_1"}]}
        t = FakeTransport({"usaspending": payload})
        out = inv.usaspending_search(t, "SpaceX", "Elon Musk")
        self.assertEqual(out[0].kind, "proven")
        self.assertIn("NASA", out[0].text)

    def test_robots_respected(self):
        t = FakeTransport({"robots.txt": b"User-agent: *\nDisallow: /private\n",
                           "example.com/page": b"<html>hello</html>"})
        fetcher = inv.PublicPageFetcher(t)
        self.assertFalse(fetcher.allowed("https://example.com/private/x"))
        with self.assertRaises(PermissionError):
            fetcher.capture("https://example.com/private/x", "X")


class TestCredentialsAndQueue(unittest.TestCase):
    def test_unverified_never_false(self):
        c = inv.SEED_CREDENTIALS[0]
        self.assertIn("UNVERIFIED", c.verdict())
        self.assertIn("not proof", c.verdict())

    def test_send_queue_requires_doug_and_never_sends(self):
        q = inv.SendQueue()
        summary = inv.recipient_summary(inv.seed_chain(), "journalist")
        q.enqueue("a reporter", "journalist", summary)
        with self.assertRaises(PermissionError):
            q.approve(0, "someone else")
        pack = q.approve(0, "Doug")
        self.assertEqual(pack["status"], "approved-by-doug-ready-to-send")
        with self.assertRaises(PermissionError):
            q.send(0)

    def test_summary_labels_alleged(self):
        s = inv.recipient_summary(inv.seed_chain(),
                                  "congressional-oversight")
        self.assertIn("## PROVEN", s)
        self.assertIn("## ALLEGED", s)
        self.assertIn("not findings of fact", s)


class TestExportAndStatus(unittest.TestCase):
    def test_export_dossier(self):
        with tempfile.TemporaryDirectory() as d:
            data = inv.export_dossier(inv.seed_chain(), d)
            self.assertTrue(data["chain_valid"])
            self.assertTrue((Path(d) / "dossier.md").exists())
            self.assertTrue((Path(d) / "dossier.json").exists())

    def test_status_no_auto_send(self):
        s = inv.status()
        self.assertFalse(s["auto_send"])
        self.assertTrue(s["chain_valid"])


if __name__ == "__main__":
    unittest.main()
