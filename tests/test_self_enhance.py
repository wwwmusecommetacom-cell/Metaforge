import unittest

from self_enhance import (Gap, SelfEnhance, WorldSearch, benchmark,
                          detect_gaps, license_verdict,
                          rank_candidates, score_candidate)


def fixture_search():
    fixtures = {
        "https://api.github.com/search/repositories?q="
        "evolutionary%20algorithm&per_page=5&sort=stars": {
            "items": [{"full_name": "x/evo-qd",
                       "html_url": "https://github.com/x/evo-qd",
                       "description": "evolutionary algorithm "
                                      "quality diversity",
                       "stargazers_count": 800,
                       "license": {"spdx_id": "MIT"},
                       "language": "Python"}]},
    }
    return WorldSearch(allow_network=False, fixtures=fixtures)


class TestGaps(unittest.TestCase):
    def test_ranked_with_reasons(self):
        gaps = detect_gaps(
            machine_status={"best_held_out": 0.9, "tools": 1},
            investigator_needs=["contract search"])
        self.assertTrue(gaps)
        self.assertTrue(all(g.reason for g in gaps))
        scores = [g.score for g in gaps]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_no_gaps_when_healthy(self):
        self.assertEqual(detect_gaps(
            machine_status={"best_held_out": 0.99, "tools": 9}), [])


class TestSearch(unittest.TestCase):
    def test_multilingual_queries(self):
        gap = Gap("g", "r", 0.8, 0.6, ["self-evolution", "agent"])
        qs = WorldSearch().queries_for(gap)
        self.assertIn("self-evolution", qs)
        self.assertTrue(any(any('\u4e00' <= ch <= '\u9fff'
                                for ch in q) for q in qs))

    def test_offline_fixture_github(self):
        found = fixture_search().search_github(
            "evolutionary algorithm")
        self.assertEqual(found[0]["name"], "x/evo-qd")
        self.assertEqual(found[0]["license"], "mit")

    def test_network_off_by_default(self):
        self.assertFalse(WorldSearch().allow_network)
        self.assertEqual(WorldSearch().search_github("x"), [])


class TestCandidates(unittest.TestCase):
    def test_license_gate(self):
        self.assertEqual(license_verdict("mit")["verdict"],
                         "adoptable-pattern")
        self.assertEqual(license_verdict("gpl-3.0")["verdict"],
                         "idea-only")
        self.assertEqual(license_verdict("unknown")["verdict"],
                         "idea-only")

    def test_ranking_relevance_beats_stars(self):
        gap = Gap("evolution-fitness", "r", 0.8, 0.6,
                  ["evolutionary algorithm", "quality diversity"])
        ranked = rank_candidates([
            {"name": "a/cooking", "url": "u1",
             "description": "recipes", "stars": 9999,
             "license": "mit"},
            {"name": "b/evolutionary-algorithm",
             "url": "u2",
             "description": "evolutionary algorithm quality "
                            "diversity", "stars": 5,
             "license": "apache-2.0"}], gap)
        self.assertEqual(ranked[0]["name"],
                         "b/evolutionary-algorithm")
        self.assertIn("reimplement",
                      ranked[0]["pattern_summary"])


class TestLoop(unittest.TestCase):
    def test_proposal_doug_gated_never_executes(self):
        se = SelfEnhance(search=fixture_search())
        out = se.run_cycle(machine_status={"best_held_out": 0.9,
                                           "tools": 9})
        self.assertEqual(out["action"], "self-enhance")
        for p in out["proposals"]:
            self.assertEqual(p["status"],
                             "awaiting_doug_approval")
            self.assertFalse(p["executed"])
            self.assertFalse(p["auto_merge"])
            self.assertFalse(p["auto_deploy"])
        self.assertTrue(se.verify_chain())

    def test_chain_tamper_detected(self):
        se = SelfEnhance()
        se.run_cycle(machine_status={"best_held_out": 0.9,
                                     "tools": 9})
        se.chain[0]["payload"] = {"tampered": True}
        self.assertFalse(se.verify_chain())

    def test_sandboxed_trial_isolated(self):
        se = SelfEnhance()
        trial = se.sandboxed_trial(
            "def tool(x):\n    return x + 1\n",
            [{"args": [1], "expected": 2}])
        self.assertTrue(trial["ran"])
        self.assertTrue(trial["isolated"])

    def test_status_honest(self):
        s = SelfEnhance().status()
        self.assertFalse(s["auto_merge"])
        self.assertIn("Doug", s["approval_required"])
        self.assertIn("unknown", s["consciousness_claim"])

    def test_benchmark_fixtures(self):
        b = benchmark()
        self.assertEqual(b["top_candidate"],
                         "x/evolutionary-algorithm-qd")
        self.assertEqual(
            b["license_verdicts"]["y/unrelated"], "idea-only")


if __name__ == "__main__":
    unittest.main()
